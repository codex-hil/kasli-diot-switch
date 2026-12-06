#!/usr/bin/env python3
"""Panel-only PCS bring-up candidate. Generates RTL, never programs hardware."""
import json
from pathlib import Path
from functools import reduce
from operator import or_
from migen import *
from migen.fhdl import verilog
from migen.genlib.cdc import MultiReg
from migen.build.xilinx.common import xilinx_special_overrides
from litex.gen import LiteXModule
from liteeth.phy.serial.basex.pcs import PCS
from shared_pma import PMA_A7_GTP_BASEX
from liteeth.phy.serial.gtp_7series import QPLL, QPLLChannel, QPLLSettings
from panel_telemetry import PanelTelemetry
from panel_startup import PanelStartup
from panel_counter_poller import PanelCounterPoller
from panel_counter_telemetry import PanelCounterTelemetry
from panel_rx_tx_pipeline import PanelRxTxPipeline
from panel_progress_pipeline import PanelProgressPipeline
from panel_trace_pipeline import PanelTracePipeline
from panel_rx_spacing_pipeline import PanelRxSpacingPipeline

class PanelDiagnostic(Module):
    def __init__(self, with_switch=False, with_counters=False, switch_width=4, with_reject_counters=False, with_first_fault=False, ingress_kbytes=2, with_tx_overflow=False, with_tx_reject=False, with_tx_progress=False, trace_port=None, with_rx_spacing=False):
        if with_rx_spacing and trace_port is None:raise ValueError('RX spacing requires explicit trace mode')
        if trace_port is not None and (type(trace_port) is not int or trace_port not in range(3) or not with_tx_progress or switch_width!=8):raise ValueError('Trace port0..2 requires TX progress and8-byte switch width')
        if with_tx_progress and not with_tx_reject:raise ValueError('TX progress requires TX reject mode')
        if with_tx_reject and not with_tx_overflow:raise ValueError('TX reject diagnostics require TX overflow mode')
        if with_tx_overflow and not (with_switch and with_counters and with_reject_counters and with_first_fault):raise ValueError('TX diagnostics require switch, counters, reject counters and first fault')
        if type(ingress_kbytes) is not int or ingress_kbytes not in (2,4):raise ValueError('Ingress buffer must be2 or4KiB')
        if ingress_kbytes!=2 and not with_switch:raise ValueError('Ingress buffer requires switch')
        if with_first_fault and not with_reject_counters:raise ValueError("First fault requires reject counters")
        if with_reject_counters and not (with_switch and with_counters):raise ValueError("Reject counters require switch and counters")
        counter_count=9 if with_first_fault else 8 if with_reject_counters else 5
        if switch_width not in (4,8,16):raise ValueError("Switch width must be4,8 or16 bytes")
        if with_counters and not with_switch:raise ValueError("Counters require switch")
        self.refp=Signal();self.refn=Signal()
        self.rxp=Signal(3);self.rxn=Signal(3)
        self.txp=Signal(3);self.txn=Signal(3);self.uart_tx=Signal(reset=1)
        self.clock_domains.cd_sys=ClockDomain('sys')
        ref=Signal()
        self.specials += Instance('IBUFDS_GTE2',i_I=self.refp,i_IB=self.refn,i_CEB=0,o_O=ref)
        self.specials += Instance('BUFG',i_I=ref,o_O=self.cd_sys.clk)
        self.submodules.startup=PanelStartup()
        reset=self.startup.reset_request
        self.submodules.qpll=qp=QPLL(gtrefclk0=ref,qpllsettings0=QPLLSettings(0b001,4,5,1))
        requests=[];links=[];rxclks=[];txclks=[];rxdata=[];rxvalid=[];rxerror=[];txdata=[];txvalid=[];txready=[];rxenabled=[];txenabled=[];txrestarts=[];rxobserved=[]
        for i in range(3):
            ch=QPLLChannel(0)
            self.comb += [ch.clk.eq(qp.channels[0].clk),ch.refclk.eq(qp.channels[0].refclk),ch.lock.eq(qp.channels[0].lock)]
            requests.append(ch.reset)
            pads=Record([('txp',1),('txn',1),('rxp',1),('rxn',1)])
            self.comb += [pads.rxp.eq(self.rxp[i]),pads.rxn.eq(self.rxn[i]),self.txp[i].eq(pads.txp),self.txn[i].eq(pads.txn)]
            phy=LiteXModule()
            phy.pcs=PCS(lsb_first=True,sgmii=False,with_autoneg=True)
            phy.pma=PMA_A7_GTP_BASEX(ch,pads,125e6,tx_cm_buf_type='BUFG',rx_cm_buf_type='BUFG')
            phy.comb += [phy.pma.tx_data.eq(phy.pcs.tbi_tx),phy.pcs.tbi_rx.eq(phy.pma.rx_data),
                         phy.pcs.tbi_rx_ce.eq(phy.pma.rx_valid),phy.pma.align.eq(phy.pcs.align),
                         phy.pma.restart.eq(phy.pcs.restart)]
            for name,value in [('reset',phy.pma.reset),('sink',phy.pcs.sink),
                               ('source',phy.pcs.source),('link_up',phy.pcs.link_up)]:
                object.__setattr__(phy,name,value)
            mapping={n:f'p{i}_{n}' for n in ['eth_tx','eth_rx','eth_tx_half','eth_rx_half']}
            setattr(self.submodules,f'phy{i}',ClockDomainsRenamer(mapping)(phy))
            self.comb += [phy.reset.eq(reset),phy.source.ready.eq(1)]
            if not with_switch:
                self.comb += [phy.sink.valid.eq(0),phy.sink.data.eq(0)]
            link_tx=Signal();getattr(self.sync,f'p{i}_eth_tx').__iadd__(link_tx.eq(phy.link_up))
            link=Signal();self.specials += MultiReg(link_tx,link)
            links.append(link)
            if with_switch:
                rxup=Signal();self.specials += MultiReg(link_tx,rxup,odomain=f'p{i}_eth_rx')
                rxclks.append(ClockSignal(f'p{i}_eth_rx'));txclks.append(ClockSignal(f'p{i}_eth_tx'))
                rxdata.append(phy.source.data);rxvalid.append(phy.source.valid);rxerror.append(phy.source.error)
                txdata.append(phy.sink.data);txvalid.append(phy.sink.valid);txready.append(phy.sink.ready)
                rxenabled.append(rxup);txenabled.append(link_tx)
                if with_tx_progress:txrestarts.append(phy.pcs.restart)
                if with_rx_spacing:
                    # Passive observation only: recovered-domain reset plus the
                    # existing SYS RX-reset request. Neither means reset completion.
                    observed=Signal(name=f'rx_reset_observed{i}')
                    self.comb += observed.eq(ResetSignal(f'p{i}_eth_rx') | phy.pma.rx_init.rx_reset | reset)
                    rxobserved.append(observed)
        self.comb += qp.channels[0].reset.eq(reduce(or_,requests))
        wb={f'i_wb_{n}':0 for n in ['cyc','stb','we','adr','dat_w','sel']}
        if with_tx_overflow:
            self.submodules.pipeline=pipeline=ResetInserter()(PanelRxSpacingPipeline(port_index=trace_port) if with_rx_spacing else PanelTracePipeline(port_index=trace_port) if trace_port is not None else PanelProgressPipeline() if with_tx_progress else PanelRxTxPipeline(with_tx_reject=with_tx_reject))
            poller=pipeline.collector
            interval=Signal(max=125000000)
            self.sync += If(reset,interval.eq(0)).Elif(interval==124999999,interval.eq(0)).Else(interval.eq(interval+1))
            self.comb += [pipeline.reset.eq(reset),pipeline.links.eq(Cat(links)),
                pipeline.start.eq((interval==124999999)&~pipeline.busy&~reset)]
            wb={f'i_wb_{n}':getattr(poller,n) for n in ['cyc','stb','we','adr','dat_w','sel']}
            wb.update(o_wb_dat_r=poller.dat_r,o_wb_ack=poller.ack,o_wb_err=poller.err)
        elif with_counters:
            self.submodules.poller=poller=ResetInserter()(PanelCounterPoller(counter_count=counter_count))
            self.submodules.telemetry=telemetry=ResetInserter()(PanelCounterTelemetry(counter_count=counter_count))
            self.comb += [poller.reset.eq(reset),telemetry.reset.eq(reset),
                telemetry.start.eq(poller.completed),telemetry.links.eq(Cat(links)),
                telemetry.valid.eq(poller.valid),telemetry.error.eq(poller.error),
                telemetry.data.eq(poller.data),telemetry.generations.eq(poller.generations)]
            interval=Signal(max=125000000)
            self.sync += If(reset,interval.eq(0)).Elif(interval==124999999,interval.eq(0)).Else(interval.eq(interval+1))
            self.comb += poller.start.eq((interval==124999999)&~poller.busy&~telemetry.busy&~reset)
            wb={f'i_wb_{n}':getattr(poller,n) for n in ['cyc','stb','we','adr','dat_w','sel']}
            wb.update(o_wb_dat_r=poller.dat_r,o_wb_ack=poller.ack,o_wb_err=poller.err)
        else:
            self.submodules.telemetry=PanelTelemetry()
            self.comb += self.telemetry.links.eq(Cat(links))
        if with_switch:
            self.specials += Instance('switch_system',p_P=3,p_W=switch_width,p_FLOOD_ONLY=False,p_DEFAULT_PORT_MASK=Constant(7,32),p_EXTENDED_RX_DIAGNOSTICS=with_reject_counters,p_FIRST_FAULT_DIAGNOSTICS=with_first_fault,
                i_clk=self.cd_sys.clk,i_rst=reset,i_rx_clk=Cat(rxclks),i_tx_clk=Cat(txclks),
                i_rx_enabled=Cat(rxenabled),i_tx_enabled=Cat(txenabled),i_rx_data=Cat(rxdata),
                i_rx_valid=Cat(rxvalid),i_rx_error=Cat(rxerror),o_tx_data=Cat(txdata),
                o_tx_valid=Cat(txvalid),i_tx_ready=Cat(txready),
                i_cpu_rx_data=0,i_cpu_rx_valid=0,i_cpu_rx_last=0,i_cpu_rx_error=0,i_cpu_tx_ready=1,
                **({'p_IBUF_KBYTES':ingress_kbytes} if ingress_kbytes!=2 else {}),
                **({'p_TX_OVERFLOW_DIAGNOSTICS':True} if with_tx_overflow else {}),
                **({'p_TX_REJECT_DIAGNOSTICS':True} if with_tx_reject else {}),
                **({'p_RX_SPACING_DIAGNOSTICS':True,'i_rx_reset_observed':Cat(rxobserved)} if with_rx_spacing else {}),
                **({'p_TRACE_PORT':trace_port} if trace_port is not None else {}),
                **({'p_TX_PROGRESS_DIAGNOSTICS':True,'i_tx_reset_observed':Cat(txrestarts)} if with_tx_progress else {}),**wb)
        self.comb += self.uart_tx.eq(self.pipeline.tx if with_tx_overflow else self.telemetry.tx)
    def ios(self):
        return {self.refp,self.refn,self.rxp,self.rxn,self.txp,self.txn,self.uart_tx}

if __name__=='__main__':
    root=Path(__file__).resolve().parents[1];out=root/'build/panel3-diagnostic-v3';out.mkdir(parents=True,exist_ok=True)
    import argparse
    args=argparse.ArgumentParser();args.add_argument('--switch',action='store_true');args.add_argument('--counters',action='store_true');args.add_argument('--reject-counters',action='store_true');args.add_argument('--first-fault',action='store_true');args.add_argument('--tx-overflow',action='store_true');args.add_argument('--tx-reject',action='store_true');args.add_argument('--tx-progress',action='store_true');args.add_argument('--rx-spacing',action='store_true');args.add_argument('--trace-port',type=int,choices=(0,1,2));args.add_argument('--switch-width',type=int,choices=(4,8,16),default=4);args.add_argument('--ingress-kbytes',type=int,choices=(2,4),default=2);a=args.parse_args()
    if a.rx_spacing and a.trace_port is None:args.error('--rx-spacing requires explicit --trace-port')
    if a.trace_port is not None and (not a.tx_progress or a.switch_width!=8):args.error('--trace-port requires --tx-progress --switch-width8')
    if a.tx_progress and not a.tx_reject:args.error('--tx-progress requires --tx-reject')
    if a.tx_reject and not a.tx_overflow:args.error('--tx-reject requires --tx-overflow')
    if a.tx_overflow and not (a.switch and a.counters and a.reject_counters and a.first_fault):args.error('--tx-overflow requires --switch --counters --reject-counters --first-fault')
    if a.ingress_kbytes!=2 and not a.switch:args.error('--ingress-kbytes requires --switch')
    if a.first_fault and not a.reject_counters:args.error('--first-fault requires --reject-counters')
    if a.reject_counters and not (a.switch and a.counters):args.error('--reject-counters requires --switch --counters')
    if a.counters and not a.switch:args.error('--counters requires --switch')
    if a.switch:
        out=root/'build/panel3-switch-v2';out.mkdir(parents=True,exist_ok=True)
    if a.counters:
        out=root/'build/panel3-switch-v3';out.mkdir(parents=True,exist_ok=True)
    if a.reject_counters:
        out=root/'build/panel3-switch-reject-v1';out.mkdir(parents=True,exist_ok=True)
    if a.first_fault:
        out=root/'build/panel3-switch-firstfault-v1';out.mkdir(parents=True,exist_ok=True)
    if a.tx_overflow:
        out=root/'build/panel3-switch-rxtx-v1';out.mkdir(parents=True,exist_ok=True)
    if a.tx_reject:
        out=root/'build/panel3-switch-txreject-v1';out.mkdir(parents=True,exist_ok=True)
    if a.tx_progress:
        out=root/'build/panel3-switch-progress-v1';out.mkdir(parents=True,exist_ok=True)
    if a.trace_port is not None:
        out=root/('build/panel3-switch-trace-v1-p'+str(a.trace_port));out.mkdir(parents=True,exist_ok=True)
    if a.rx_spacing:
        out=out.with_name(out.name+'-kd09-rxspacing');out.mkdir(parents=True,exist_ok=True)
    if a.switch_width!=4:
        if not a.switch:args.error('--switch-width requires --switch')
        out=out.with_name(out.name+'-w'+str(a.switch_width));out.mkdir(parents=True,exist_ok=True)
    if a.ingress_kbytes!=2:
        out=out.with_name(out.name+'-ib'+str(a.ingress_kbytes));out.mkdir(parents=True,exist_ok=True)
    m=PanelDiagnostic(with_switch=a.switch,with_counters=a.counters,switch_width=a.switch_width,with_reject_counters=a.reject_counters,with_first_fault=a.first_fault,ingress_kbytes=a.ingress_kbytes,with_tx_overflow=a.tx_overflow,with_tx_reject=a.tx_reject,with_tx_progress=a.tx_progress,trace_port=a.trace_port,with_rx_spacing=a.rx_spacing);v=verilog.convert(m,ios=m.ios(),name='panel_diagnostic',special_overrides=xilinx_special_overrides)
    (out/'panel_diagnostic.v').write_text(v.main_source)
    for n,s in v.data_files.items():(out/n).write_text(s)
    print(out/'panel_diagnostic.v')
