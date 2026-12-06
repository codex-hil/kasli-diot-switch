"""KD07 all-or-nothing KD06 plus three sequential physical TX progress banks."""
from migen import *
from panel_rx_tx_poller import PanelRxTxPoller
from panel_tx_progress_poller import PanelTxProgressPoller
class PanelProgressPoller(Module):
 def __init__(self,timeout=1250000):
  self.submodules.base=base=PanelRxTxPoller(timeout,with_tx_reject=True)
  ports=[]
  for n in range(3):
   p=PanelTxProgressPoller(timeout,port_index=n);setattr(self.submodules,'progress'+str(n),p);ports.append(p)
  children=[base]+ports
  self.start=Signal();self.busy=Signal();self.valid=Signal();self.completed=Signal();self.error=Signal(3);self.error_source=Signal(3)
  self.data=Signal(4544);self.generations=Signal(224)
  self.cyc=Signal();self.stb=Signal();self.we=Signal();self.adr=Signal(18);self.dat_w=Signal(32);self.sel=Signal(4);self.dat_r=Signal(32);self.ack=Signal();self.err=Signal()
  self.submodules.fsm=fsm=FSM(reset_state='IDLE');selected=[]
  for n,p in enumerate(children):
   use=Signal();selected.append(use)
   self.comb += [use.eq(fsm.ongoing('START'+str(n))|fsm.ongoing('WAIT'+str(n))),p.dat_r.eq(self.dat_r),p.ack.eq(self.ack&use),p.err.eq(self.err&use)]
  for name in ('cyc','stb','we','adr','dat_w','sel'):
   value=0
   for use,p in zip(selected,children):value=Mux(use,getattr(p,name),value)
   self.comb += getattr(self,name).eq(value)
  self.comb += self.busy.eq(~fsm.ongoing('IDLE'));self.sync += self.completed.eq(0)
  fsm.act('IDLE',If(self.start,NextValue(self.valid,0),NextValue(self.error,0),NextValue(self.error_source,0),NextState('START0')))
  for n,p in enumerate(children):
   fsm.act('START'+str(n),p.start.eq(1),NextState('WAIT'+str(n)))
   fsm.act('WAIT'+str(n),If(p.completed,If(p.valid,NextState('PUBLISH' if n==3 else 'START'+str(n+1))).Else(NextValue(self.error,p.error),NextValue(self.error_source,base.error_source if n==0 else n+2),NextState('FAILED'))))
  fsm.act('PUBLISH',NextValue(self.data,Cat(base.rx_data,base.tx_data,*[p.data for p in ports])),NextValue(self.generations,Cat(base.rx_generations,base.tx_generation,*[p.generation for p in ports])),NextValue(self.valid,1),NextValue(self.completed,1),NextState('IDLE'))
  fsm.act('FAILED',NextValue(self.valid,0),NextValue(self.completed,1),NextState('IDLE'))
