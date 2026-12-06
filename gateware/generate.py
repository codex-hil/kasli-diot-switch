#!/usr/bin/env python3
"""Elaborate a real LiteEth PCS/GTP + SatCat5 subsystem, without a CPU runtime."""
import argparse
import json
import sys
from pathlib import Path
from functools import reduce
from operator import or_
from migen import *
from migen.fhdl import verilog
from migen.genlib.cdc import MultiReg
from litex.gen import LiteXModule
from cdc_clocking import CDCS7PLL as S7PLL
from liteeth.phy.serial.basex.pcs import PCS
from shared_pma import PMA_A7_GTP_BASEX
from liteeth.phy.a7_1000basex import A7_1000BASEX
from liteeth.phy.serial.gtp_7series import QPLL,QPLLChannel,QPLLSettings

ROOT=Path(__file__).resolve().parents[1]
class Subsystem(Module):
 def __init__(self,n,shared=False,common_diot_ref=False,flood=False,port_mask=None,forced=False):
  self.clock_domains.cd_sys=ClockDomain('sys')
  self.clk=Signal(name='clk');self.rst=Signal(name='rst')
  # Explicit global distribution: normal synthesis did not infer a sys BUFG.
  self.specials += Instance('BUFG', i_I=self.clk, o_O=self.cd_sys.clk)
  self.comb += self.cd_sys.rst.eq(self.rst)
  self.refp=Signal((n+3)//4,name='refp');self.refn=Signal((n+3)//4,name='refn')
  self.rxp=Signal(n,name='rxp');self.rxn=Signal(n,name='rxn')
  self.txp=Signal(n,name='txp');self.txn=Signal(n,name='txn')
  rxclks=[];txclks=[];rd=[];rv=[];re=[];td=[];tv=[];tr=[];up_rx=[];up_tx=[]
  diot_tx=None
  for q in range((n+3)//4):
   ref=Signal(name=f'ref{q}')
   ref_pin_p=Signal();ref_pin_n=Signal()
   self.specials += [Instance('IBUF',i_I=self.refp[q],o_O=ref_pin_p),
                     Instance('IBUF',i_I=self.refn[q],o_O=ref_pin_n)]
   self.specials += Instance('IBUFDS_GTE2',i_I=ref_pin_p,i_IB=ref_pin_n,i_CEB=0,o_O=ref)
   qp=QPLL(gtrefclk0=ref,qpllsettings0=QPLLSettings(0b001,4,5,1))
   self.submodules += qp
   requests=[]
   shared_tx=None
   if shared and common_diot_ref and q==1:
    # Both DIOT reference pairs come from the same Si53312 clock fanout.
    shared_tx=diot_tx
   elif shared:
    refbuf=Signal()
    self.specials += Instance('BUFG',i_I=ref,o_O=refbuf)
    cm=S7PLL();self.submodules += cm
    cd_full=ClockDomain(f'q{q}_tx');cd_half=ClockDomain(f'q{q}_tx_half')
    self.clock_domains += [cd_full,cd_half]
    cm.register_clkin(refbuf,125e6)
    cm.create_clkout(cd_full,125e6,buf='BUFG',with_reset=False)
    cm.create_clkout(cd_half,62.5e6,buf='BUFG',with_reset=False)
    self.comb += cm.reset.eq(self.rst)
    shared_tx=(cd_full.clk,cd_half.clk,cm.locked)
    if q==0: diot_tx=shared_tx
   for lane in range(min(4,n-4*q)):
    i=4*q+lane
    # Each PHY owns its reset request; the actual common PLL is driven once.
    ch=QPLLChannel(0)
    self.comb += [ch.clk.eq(qp.channels[0].clk),ch.refclk.eq(qp.channels[0].refclk),ch.lock.eq(qp.channels[0].lock)]
    requests.append(ch.reset)
    pads=Record([('txp',1),('txn',1),('rxp',1),('rxn',1)])
    self.specials += [Instance('IBUF',i_I=self.rxp[i],o_O=pads.rxp),
                      Instance('IBUF',i_I=self.rxn[i],o_O=pads.rxn),
                      Instance('OBUF',i_I=pads.txp,o_O=self.txp[i]),
                      Instance('OBUF',i_I=pads.txn,o_O=self.txn[i])]
    if not shared:
     phy=A7_1000BASEX(ch,pads,125e6,with_csr=False,pcs_kwargs={'sgmii':False,'with_autoneg':not forced},
                     tx_cm_type='PLL',rx_cm_type='MMCM',rx_cm_buf_type='BUFH')
    else:
     phy=LiteXModule()
     phy.pcs=PCS(lsb_first=True,sgmii=False,with_autoneg=not forced)
     phy.pma=PMA_A7_GTP_BASEX(ch,pads,125e6,shared_tx=shared_tx,
                             rx_cm_type='PLL' if i%2 else 'MMCM',
                             rx_out_buf_type='BUFH' if lane<2 else 'BUFG',
                             rx_cm_buf_type='BUFH' if lane<2 else 'BUFG')
     phy.comb += [phy.pma.tx_data.eq(phy.pcs.tbi_tx),phy.pcs.tbi_rx.eq(phy.pma.rx_data),
                  phy.pcs.tbi_rx_ce.eq(phy.pma.rx_valid),phy.pma.align.eq(phy.pcs.align),phy.pma.restart.eq(phy.pcs.restart)]
     for name,value in [('reset',phy.pma.reset),('source',phy.pcs.source),('sink',phy.pcs.sink),('link_up',phy.pcs.link_up)]:
      object.__setattr__(phy,name,value)
    mapping={k:f'p{i}_{k}' for k in ['eth_tx','eth_rx','eth_tx_half','eth_rx_half']}
    self.submodules += ClockDomainsRenamer(mapping)(phy)
    self.comb += [phy.reset.eq(self.rst),phy.source.ready.eq(1)]
    txd=Signal(8,name=f'txd{i}');txv=Signal(name=f'txv{i}')
    rxup=Signal();txup=Signal()
    # A combinational PCS link expression must not feed async crossings/reset.
    link_stage=Module();link_tx=Signal()
    link_stage.sync += link_tx.eq(phy.link_up)
    self.submodules += ClockDomainsRenamer(f'p{i}_eth_tx')(link_stage)
    self.specials += MultiReg(link_tx,rxup,odomain=f'p{i}_eth_rx')
    self.comb += txup.eq(link_tx)
    self.comb += [phy.sink.data.eq(txd),phy.sink.valid.eq(txv)]
    rxclks.append(ClockSignal(f'p{i}_eth_rx'));txclks.append(ClockSignal(f'p{i}_eth_tx'))
    rd.append(phy.source.data);rv.append(phy.source.valid);re.append(phy.source.error)
    td.append(txd);tv.append(txv);tr.append(phy.sink.ready);up_rx.append(rxup);up_tx.append(txup)
   self.comb += qp.channels[0].reset.eq(reduce(or_,requests))
  self.cpu_rx_data=Signal(8,name='cpu_rx_data');self.cpu_rx_valid=Signal(name='cpu_rx_valid');self.cpu_rx_last=Signal(name='cpu_rx_last');self.cpu_rx_error=Signal(name='cpu_rx_error');self.cpu_rx_ready=Signal(name='cpu_rx_ready')
  self.cpu_tx_data=Signal(8,name='cpu_tx_data');self.cpu_tx_valid=Signal(name='cpu_tx_valid');self.cpu_tx_last=Signal(name='cpu_tx_last');self.cpu_tx_ready=Signal(name='cpu_tx_ready')
  self.wb_cyc=Signal(name='wb_cyc');self.wb_stb=Signal(name='wb_stb');self.wb_we=Signal(name='wb_we');self.wb_adr=Signal(18,name='wb_adr');self.wb_dat_w=Signal(32,name='wb_dat_w');self.wb_sel=Signal(4,name='wb_sel');self.wb_dat_r=Signal(32,name='wb_dat_r');self.wb_ack=Signal(name='wb_ack');self.wb_err=Signal(name='wb_err')
  kw={}
  for name in ['cpu_rx_data','cpu_rx_valid','cpu_rx_last','cpu_rx_error','cpu_tx_ready','wb_cyc','wb_stb','wb_we','wb_adr','wb_dat_w','wb_sel']:kw['i_'+name]=getattr(self,name)
  for name in ['cpu_rx_ready','cpu_tx_data','cpu_tx_valid','cpu_tx_last','wb_dat_r','wb_ack','wb_err']:kw['o_'+name]=getattr(self,name)
  self.specials += Instance('switch_system',p_P=n,p_W=4 if n<4 else (8 if n<8 else 16),
   p_FLOOD_ONLY=flood,p_DEFAULT_PORT_MASK=Constant((1<<(n+1))-1 if port_mask is None else port_mask,32),
   i_clk=self.cd_sys.clk,i_rst=self.rst,i_rx_clk=Cat(rxclks),i_tx_clk=Cat(txclks),
   i_rx_enabled=Cat(up_rx),i_tx_enabled=Cat(up_tx),i_rx_data=Cat(rd),i_rx_valid=Cat(rv),i_rx_error=Cat(re),o_tx_data=Cat(td),o_tx_valid=Cat(tv),i_tx_ready=Cat(tr),**kw)
 def ios(self):
  return {v for k,v in vars(self).items() if isinstance(v,Signal)}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--ports',type=int,default=2);p.add_argument('--shared-tx',action='store_true');p.add_argument('--common-diot-ref',action='store_true');p.add_argument('--flood-only',action='store_true');p.add_argument('--port-mask',type=lambda x:int(x,0));p.add_argument('--forced-link',action='store_true');a=p.parse_args()
 if a.common_diot_ref and not a.shared_tx:p.error('--common-diot-ref requires --shared-tx')
 if a.ports not in [2,4,8,11,12]:p.error('Supported port counts:2,4,8,11,12')
 m=Subsystem(a.ports,a.shared_tx,a.common_diot_ref,a.flood_only,a.port_mask,a.forced_link);out=ROOT/'build'/f'full-{a.ports}{"-diot-shared" if a.common_diot_ref else ("-shared" if a.shared_tx else "")}{"-flood" if a.flood_only else ""}{"-forced" if a.forced_link else ""}';out.mkdir(exist_ok=True,parents=True)
 from migen.build.xilinx.common import xilinx_special_overrides
 result=verilog.convert(m,ios=m.ios(),name='switch_top',special_overrides=xilinx_special_overrides)
 (out/'switch_top.v').write_text(result.main_source)
 for name,content in result.data_files.items(): (out/name).write_text(content)
 print(out/'switch_top.v')
