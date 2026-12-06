"""Opt-in combined collector/UART. Single outstanding acquisition or packet."""
from migen import *
from panel_progress_poller import PanelProgressPoller
from panel_progress_telemetry import PanelProgressTelemetry

class PanelProgressPipeline(Module):
    def __init__(self, timeout=1250000, divisor=1085):
        self.submodules.collector=p=PanelProgressPoller(timeout)
        self.submodules.telemetry=u=PanelProgressTelemetry(divisor)
        self.start=Signal();self.busy=Signal();self.links=Signal(3)
        self.tx=u.tx;self.packet_done=u.done
        self.comb += [self.busy.eq(p.busy | u.busy | p.completed),
            p.start.eq(self.start & ~self.busy),u.start.eq(p.completed),
            u.links.eq(self.links),u.valid.eq(p.valid),u.error.eq(p.error),
            u.error_source.eq(p.error_source),u.data.eq(p.data),
            u.generations.eq(p.generations)]
