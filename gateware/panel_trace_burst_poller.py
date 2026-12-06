"""Atomic bounded chunk of at most8 physical trace rows. No top integration."""
from migen import *
from panel_trace_row_poller import PanelTraceRowPoller
class PanelTraceBurstPoller(Module):
 def __init__(self,timeout=1250000,port_index=0):
  self.submodules.row=p=PanelTraceRowPoller(timeout=timeout,port_index=port_index)
  self.start=Signal();self.start_index=Signal(6);self.busy=Signal();self.completed=Signal();self.valid=Signal();self.error=Signal(3)
  self.data=Signal(8*448);self.session=Signal(64);self.first_index=Signal(6);self.row_count=Signal(4);self.total_count=Signal(7);self.next_index=Signal(6)
  for name in ('cyc','stb','we','adr','dat_w','sel','dat_r','ack','err'):setattr(self,name,getattr(p,name))
  first=Signal(6);index=Signal(6);slot=Signal(3);session=Signal(64);metadata=Signal(14);count=Signal(7);used=Signal(4);following=Signal(6)
  shadow=Array(Signal(448,name=f'trace_row{i}') for i in range(8))
  self.submodules.fsm=fsm=FSM(reset_state='IDLE')
  self.comb += [self.busy.eq(~fsm.ongoing('IDLE')),p.requested_index.eq(index)]
  self.sync += self.completed.eq(0)
  fsm.act('IDLE',If(self.start,NextValue(first,self.start_index),NextValue(index,self.start_index),NextValue(slot,0),NextValue(self.valid,0),NextValue(self.error,0),NextState('START_ROW')))
  fsm.act('START_ROW',p.start.eq(1),NextState('WAIT_ROW'))
  fsm.act('WAIT_ROW',If(p.completed,
   If(~p.valid,NextValue(self.error,p.error),NextState('FAILED'))
   .Elif((p.index!=index)|((slot!=0)&((p.session!=session)|(p.data[262:276]!=metadata))),NextValue(self.error,4),NextState('FAILED'))
   .Else(NextValue(shadow[slot],p.data),
    If(slot==0,NextValue(session,p.session),NextValue(metadata,p.data[262:276]),NextValue(count,p.data[262:269])),
    If((slot==7)|(index+1==p.data[262:269]),NextValue(used,slot+1),NextValue(following,Mux(index+1==p.data[262:269],0,index+1)),NextState('PUBLISH'))
    .Else(NextValue(slot,slot+1),NextValue(index,index+1),NextState('START_ROW')))))
  fsm.act('PUBLISH',NextValue(self.data,Cat(*[Mux(i<used,shadow[i],Constant(0,448)) for i in range(8)])),NextValue(self.session,session),NextValue(self.first_index,first),NextValue(self.row_count,used),NextValue(self.total_count,count),NextValue(self.next_index,following),NextValue(self.valid,1),NextValue(self.completed,1),NextState('IDLE'))
  fsm.act('FAILED',NextValue(self.valid,0),NextValue(self.completed,1),NextState('IDLE'))
