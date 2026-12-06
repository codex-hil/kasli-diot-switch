"""Sequential RX/TX snapshot collection on one Wishbone bus.

Publication is all-or-nothing; source snapshots occur at distinct times.
Does not change legacy pollers or instantiate any UART/top-level hardware.
"""
from migen import *
from panel_counter_poller import PanelCounterPoller
from panel_tx_overflow_poller import PanelTxOverflowPoller

class PanelRxTxPoller(Module):
    def __init__(self, timeout=1250000, with_tx_reject=False):
        self.submodules.rx=rx=PanelCounterPoller(timeout=timeout,counter_count=9)
        self.submodules.tx=tx=PanelTxOverflowPoller(timeout=timeout,counter_count=20 if with_tx_reject else 4)
        self.start=Signal();self.busy=Signal();self.valid=Signal();self.completed=Signal()
        self.error=Signal(3);self.error_source=Signal(2)
        self.rx_data=Signal(1728);self.tx_data=Signal(1280 if with_tx_reject else 256)
        self.rx_generations=Signal(96);self.tx_generation=Signal(32)
        self.cyc=Signal();self.stb=Signal();self.we=Signal();self.adr=Signal(18)
        self.dat_w=Signal(32);self.sel=Signal(4);self.dat_r=Signal(32)
        self.ack=Signal();self.err=Signal()
        use_rx=Signal();use_tx=Signal()
        for name in ('cyc','stb','we','adr','dat_w','sel'):
            self.comb += getattr(self,name).eq(Mux(use_rx,getattr(rx,name),Mux(use_tx,getattr(tx,name),0)))
        for child,selected in ((rx,use_rx),(tx,use_tx)):
            self.comb += [child.dat_r.eq(self.dat_r),child.ack.eq(self.ack & selected),child.err.eq(self.err & selected)]
        self.submodules.fsm=fsm=FSM(reset_state='IDLE')
        self.comb += [self.busy.eq(~fsm.ongoing('IDLE')),
            use_rx.eq(fsm.ongoing('RX_START') | fsm.ongoing('RX_WAIT')),
            use_tx.eq(fsm.ongoing('TX_START') | fsm.ongoing('TX_WAIT'))]
        self.sync += self.completed.eq(0)
        fsm.act('IDLE',If(self.start,NextValue(self.valid,0),NextValue(self.error,0),NextValue(self.error_source,0),NextState('RX_START')))
        fsm.act('RX_START',rx.start.eq(1),NextState('RX_WAIT'))
        fsm.act('RX_WAIT',If(rx.completed,
            If(rx.valid,NextState('TX_START')).Else(NextValue(self.error,rx.error),NextValue(self.error_source,1),NextState('FAILED'))))
        fsm.act('TX_START',tx.start.eq(1),NextState('TX_WAIT'))
        fsm.act('TX_WAIT',If(tx.completed,
            If(tx.valid,NextState('PUBLISH')).Else(NextValue(self.error,tx.error),NextValue(self.error_source,2),NextState('FAILED'))))
        fsm.act('PUBLISH',NextValue(self.rx_data,rx.data),NextValue(self.tx_data,tx.data),
            NextValue(self.rx_generations,rx.generations),NextValue(self.tx_generation,tx.generation),
            NextValue(self.valid,1),NextValue(self.completed,1),NextState('IDLE'))
        fsm.act('FAILED',NextValue(self.valid,0),NextValue(self.completed,1),NextState('IDLE'))
