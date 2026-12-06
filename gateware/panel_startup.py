"""Finite SYS-clock startup hold; no board reset outputs or oscillator watchdog."""
from migen import *

class PanelStartup(Module):
    def __init__(self, bits=20):
        if bits < 2:
            raise ValueError('Startup delay requires at least two bits')
        self.reset_request=Signal(reset=1)
        count=Signal(bits)
        self.sync += If(count != 2**bits-1,count.eq(count+1))
        self.sync += self.reset_request.eq(count != 2**bits-1)
