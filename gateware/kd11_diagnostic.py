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

class KD11Diagnostic(Module):
    def __init__(self):
        with_switch=True
        with_tx_progress=False
        with_rx_spacing=False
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
        # Two PLLs, each with four outputs; 1GHz VCO from the existing125MHz SYS.
        virtual_clocks=[]
        locks=[]
        for block, divisors in enumerate(((8,9,10,11),(12,13,14,15))):
            fb_raw=Signal();fb=Signal();locked=Signal();locks.append(locked)
            raw=[Signal() for _ in divisors]
            self.specials += Instance('BUFG',i_I=fb_raw,o_O=fb)
            params=dict(p_CLKIN1_PERIOD=8.0,p_DIVCLK_DIVIDE=1,p_CLKFBOUT_MULT=8,
                        i_CLKIN1=self.cd_sys.clk,i_CLKFBIN=fb,o_CLKFBOUT=fb_raw,
                        i_RST=reset,i_PWRDWN=0,o_LOCKED=locked)
            for local, divisor in enumerate(divisors):
                index=4*block+local
                cd=ClockDomain('virtual'+str(index))
                setattr(self.clock_domains,'cd_virtual'+str(index),cd)
                params['p_CLKOUT'+str(local)+'_DIVIDE']=divisor
                params['o_CLKOUT'+str(local)]=raw[local]
                self.specials += Instance('BUFG',i_I=raw[local],o_O=cd.clk)
                self.comb += cd.rst.eq(reset|~locked)
                virtual_clocks.append(cd.clk)
            self.specials += Instance('PLLE2_BASE',**params)
        fabric_reset=Signal()
        self.comb += fabric_reset.eq(reset|~locks[0]|~locks[1])
        self.specials += Instance('kd11_diagnostic_system',
            i_sys_clk=self.cd_sys.clk,i_reset_p=fabric_reset,i_lane_clocks=Cat(virtual_clocks),
            i_sfp_rx_clocks=Cat(rxclks),i_sfp_tx_clocks=Cat(txclks),
            i_sfp_rx_enabled=Cat(rxenabled),i_sfp_tx_enabled=Cat(txenabled),
            i_sfp_rx_data=Cat(rxdata),i_sfp_rx_valid=Cat(rxvalid),i_sfp_rx_error=Cat(rxerror),
            o_sfp_tx_data=Cat(txdata),o_sfp_tx_valid=Cat(txvalid),i_sfp_tx_ready=Cat(txready),
            i_wb_cyc=0,i_wb_stb=0,i_wb_we=0,i_wb_adr=0,i_wb_dat_w=0,i_wb_sel=0)
        self.submodules.telemetry=PanelTelemetry()
        self.comb += [self.telemetry.links.eq(Cat(links)),self.uart_tx.eq(self.telemetry.tx)]
    def ios(self):
        return {self.refp,self.refn,self.rxp,self.rxn,self.txp,self.txn,self.uart_tx}

if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]
    out=root/'build/kd11-diagnostic-v1';out.mkdir(parents=True,exist_ok=True)
    m=KD11Diagnostic()
    v=verilog.convert(m,ios=m.ios(),name='kd11_diagnostic',special_overrides=xilinx_special_overrides)
    (out/'kd11_diagnostic.v').write_text(v.main_source)
    for n,data in v.data_files.items():(out/n).write_text(data)
    (out/'clock-plan.json').write_text(json.dumps({'status':'GENERATED_NOT_SYNTHESIZED_OR_ROUTED','virtual_mhz':[1000/d for d in (8,9,10,11,12,13,14,15)],'virtual_plls':2,'virtual_bufgs':10,'physical_sfp':3,'programmed_hardware':False},indent=2)+'\n')
    print(out/'kd11_diagnostic.v')
