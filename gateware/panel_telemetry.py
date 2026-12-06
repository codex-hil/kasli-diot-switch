"""Read-only periodic UART telemetry; inputs must already be SYS-synchronous."""
from migen import *

class PanelTelemetry(Module):
    def __init__(self, divisor=1085, interval=125000000):
        if divisor < 2 or interval < 100 * divisor:
            raise ValueError('Invalid UART divisor or reporting interval')
        self.links = Signal(3)
        self.tx = Signal(reset=1)
        timer = Signal(max=interval)
        baud = Signal(max=divisor)
        bit = Signal(max=10)
        byte = Signal(3)
        busy = Signal()
        shift = Signal(10, reset=1023)
        seq = Signal(8)
        captured = Signal(3)
        payload = Array([Constant(0x4b, 8), Constant(0x44, 8), Constant(1, 8),
                         seq, Cat(captured, Constant(0,5)),
                         0x4b ^ 0x44 ^ 1 ^ seq ^ captured])
        self.comb += self.tx.eq(Mux(busy, shift[0], 1))
        self.sync += [
            If(timer == interval-1,
               timer.eq(0),
               If(~busy, captured.eq(self.links), byte.eq(0), bit.eq(0),
                  baud.eq(0), shift.eq((0x4b << 1) | 512), busy.eq(1))
            ).Else(timer.eq(timer+1)),
            If(busy,
               If(baud == divisor-1,
                  baud.eq(0),
                  If(bit == 9,
                     bit.eq(0),
                     If(byte == 5, busy.eq(0), seq.eq(seq+1))
                     .Else(byte.eq(byte+1), shift.eq(Cat(Constant(0,1),payload[byte+1],Constant(1,1))))
                  ).Else(bit.eq(bit+1), shift.eq(Cat(shift[1:],Constant(1,1))))
               ).Else(baud.eq(baud+1)))
        ]
