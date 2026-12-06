"""Opt-in combined collector/UART. Single outstanding acquisition or packet."""
from migen import *
from panel_rx_tx_poller import PanelRxTxPoller
from panel_rx_tx_telemetry import PanelRxTxTelemetry

class PanelRxTxPipeline(Module):
    def __init__(self, timeout=1250000, divisor=1085, with_tx_reject=False):
        self.submodules.collector=p=PanelRxTxPoller(timeout,with_tx_reject=with_tx_reject)
        self.submodules.telemetry=u=PanelRxTxTelemetry(divisor,with_tx_reject=with_tx_reject)
        self.start=Signal();self.busy=Signal();self.links=Signal(3)
        self.tx=u.tx;self.packet_done=u.done
        self.comb += [self.busy.eq(p.busy | u.busy | p.completed),
            p.start.eq(self.start & ~self.busy),u.start.eq(p.completed),
            u.links.eq(self.links),u.valid.eq(p.valid),u.error.eq(p.error),
            u.error_source.eq(p.error_source),u.data.eq(Cat(p.rx_data,p.tx_data)),
            u.generations.eq(Cat(p.rx_generations,p.tx_generation))]
