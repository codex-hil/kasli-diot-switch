"""KD09 sequential shared-bus acquisition; independent per-bank validity."""
from migen import *
from panel_trace_pipeline import PanelTraceCollector
from panel_rx_spacing_poller import PanelRxSpacingPoller
from panel_rx_spacing_telemetry import PanelRxSpacingTelemetry

BASE_FIELDS=('valid','error','error_source','data','generations','trace_valid',
             'trace_error','trace_first','trace_used','trace_total','trace_next','trace_data')


class PanelRxSpacingCollector(Module):
    def __init__(self, timeout=1250000, port_index=0):
        self.submodules.base=base=PanelTraceCollector(timeout, port_index)
        readers=[]
        for p in range(3):
            reader=PanelRxSpacingPoller(timeout, p)
            setattr(self.submodules, 'spacing%d'%p, reader)
            readers.append(reader)
        self.start=Signal();self.busy=Signal();self.completed=Signal()
        for name in BASE_FIELDS: setattr(self,name,Signal.like(getattr(base,name)))
        self.spacing_valid=Signal(3);self.spacing_errors=Signal(9)
        self.spacing_generations=Signal(96);self.spacing_data=Signal(2304)
        self.cyc=Signal();self.stb=Signal();self.we=Signal();self.adr=Signal(18)
        self.dat_w=Signal(32);self.sel=Signal(4);self.dat_r=Signal(32)
        self.ack=Signal();self.err=Signal()
        self.submodules.fsm=fsm=FSM(reset_state='IDLE')
        owners=[];children=[base]+readers
        for i,child in enumerate(children):
            active=Signal();owners.append(active)
            self.comb += [active.eq(fsm.ongoing('START%d'%i)|fsm.ongoing('WAIT%d'%i)),
                child.dat_r.eq(self.dat_r),child.ack.eq(self.ack&active),child.err.eq(self.err&active)]
            fsm.act('START%d'%i,child.start.eq(1),NextState('WAIT%d'%i))
            fsm.act('WAIT%d'%i,If(child.completed,NextState('PUBLISH' if i==3 else 'START%d'%(i+1))))
        for name in ('cyc','stb','we','adr','dat_w','sel'):
            value=Constant(0,len(getattr(self,name)))
            for owner,child in reversed(list(zip(owners,children))):
                value=Mux(owner,getattr(child,name),value)
            self.comb += getattr(self,name).eq(value)
        self.comb += self.busy.eq(~fsm.ongoing('IDLE'))
        self.sync += self.completed.eq(0)
        fsm.act('IDLE',If(self.start,NextValue(self.valid,0),NextValue(self.trace_valid,0),
            NextValue(self.spacing_valid,0),NextValue(self.spacing_data,0),
            NextValue(self.spacing_generations,0),NextState('START0')))
        fsm.act('PUBLISH',*[NextValue(getattr(self,name),getattr(base,name)) for name in BASE_FIELDS],
            NextValue(self.spacing_valid,Cat(*[r.valid for r in readers])),
            NextValue(self.spacing_errors,Cat(*[r.error for r in readers])),
            NextValue(self.spacing_generations,Cat(*[r.generation for r in readers])),
            NextValue(self.spacing_data,Cat(*[r.data for r in readers])),
            NextValue(self.completed,1),NextState('IDLE'))


class PanelRxSpacingPipeline(Module):
    def __init__(self, timeout=1250000, divisor=1085, port_index=0):
        self.submodules.collector=c=PanelRxSpacingCollector(timeout,port_index)
        self.submodules.telemetry=u=PanelRxSpacingTelemetry(divisor)
        self.start=Signal();self.busy=Signal();self.links=Signal(3)
        self.tx=u.tx;self.packet_done=u.done
        self.comb += [self.busy.eq(c.busy|u.busy|c.completed),c.start.eq(self.start&~self.busy),
            u.start.eq(c.completed),u.links.eq(self.links),u.trace_port.eq(port_index)]
        for name in BASE_FIELDS+('spacing_valid','spacing_errors','spacing_generations','spacing_data'):
            self.comb += getattr(u,name).eq(getattr(c,name))
