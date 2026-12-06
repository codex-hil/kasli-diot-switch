"""Explicit KD08 shared-bus collector and atomic counter/trace UART pipeline."""
from migen import *
from panel_progress_poller import PanelProgressPoller
from panel_trace_burst_poller import PanelTraceBurstPoller
from panel_trace_telemetry import PanelTraceTelemetry
class PanelTraceCollector(Module):
 def __init__(self,timeout=1250000,port_index=0):
  self.submodules.counters=c=PanelProgressPoller(timeout)
  self.submodules.trace=t=PanelTraceBurstPoller(timeout,port_index)
  self.start=Signal();self.busy=Signal();self.completed=Signal();self.valid=Signal();self.error=Signal(3);self.error_source=Signal(3)
  self.data=Signal(4544);self.generations=Signal(224)
  self.trace_valid=Signal();self.trace_error=Signal(3);self.trace_first=Signal(6);self.trace_used=Signal(4);self.trace_total=Signal(7);self.trace_next=Signal(6);self.trace_data=Signal(3584)
  self.cyc=Signal();self.stb=Signal();self.we=Signal();self.adr=Signal(18);self.dat_w=Signal(32);self.sel=Signal(4);self.dat_r=Signal(32);self.ack=Signal();self.err=Signal()
  index=Signal(6)
  self.submodules.fsm=fsm=FSM(reset_state='IDLE');uses=[]
  for n,p in enumerate((c,t)):
   use=Signal();uses.append(use)
   self.comb += [use.eq(fsm.ongoing('START'+str(n))|fsm.ongoing('WAIT'+str(n))),p.dat_r.eq(self.dat_r),p.ack.eq(self.ack&use),p.err.eq(self.err&use)]
  for name in ('cyc','stb','we','adr','dat_w','sel'):self.comb += getattr(self,name).eq(Mux(uses[0],getattr(c,name),Mux(uses[1],getattr(t,name),0)))
  self.comb += [self.busy.eq(~fsm.ongoing('IDLE')),t.start_index.eq(index)]
  self.sync += self.completed.eq(0)
  fsm.act('IDLE',If(self.start,NextValue(self.valid,0),NextValue(self.trace_valid,0),NextState('START0')))
  fsm.act('START0',c.start.eq(1),NextState('WAIT0'))
  fsm.act('WAIT0',If(c.completed,NextState('START1')))
  fsm.act('START1',t.start.eq(1),NextState('WAIT1'))
  fsm.act('WAIT1',If(t.completed,NextState('PUBLISH')))
  fsm.act('PUBLISH',NextValue(self.valid,c.valid),NextValue(self.error,c.error),NextValue(self.error_source,c.error_source),
   If(c.valid,NextValue(self.data,c.data),NextValue(self.generations,c.generations)),
   NextValue(self.trace_valid,t.valid),NextValue(self.trace_error,t.error),
   If(t.valid,NextValue(self.trace_data,t.data),NextValue(self.trace_first,t.first_index),NextValue(self.trace_used,t.row_count),NextValue(self.trace_total,t.total_count),NextValue(self.trace_next,t.next_index),NextValue(index,t.next_index)).Else(NextValue(index,0)),
   NextValue(self.completed,1),NextState('IDLE'))
class PanelTracePipeline(Module):
 def __init__(self,timeout=1250000,divisor=1085,port_index=0):
  self.submodules.collector=p=PanelTraceCollector(timeout,port_index)
  self.submodules.telemetry=u=PanelTraceTelemetry(divisor)
  self.start=Signal();self.busy=Signal();self.links=Signal(3);self.tx=u.tx;self.packet_done=u.done
  self.comb += [self.busy.eq(p.busy|u.busy|p.completed),p.start.eq(self.start&~self.busy),u.start.eq(p.completed),u.links.eq(self.links),u.trace_port.eq(port_index)]
  for name in ('valid','error','error_source','data','generations','trace_valid','trace_error','trace_first','trace_used','trace_total','trace_next','trace_data'):self.comb += getattr(u,name).eq(getattr(p,name))
