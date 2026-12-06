"""Opt-in KD05/271-byte UART: RX KD04 fields plus four TX counters.
Sequential snapshots, atomic packet latch; legacy telemetry unchanged.
"""
from migen import *

class PanelRxTxTelemetry(Module):
    def __init__(self, divisor=1085, with_tx_reject=False):
        data_bits=3008 if with_tx_reject else 1984;packet_length=399 if with_tx_reject else 271;version=6 if with_tx_reject else 5
        if divisor<2:raise ValueError('Invalid UART divisor')
        self.start=Signal();self.busy=Signal();self.done=Signal();self.tx=Signal(reset=1)
        self.links=Signal(3);self.valid=Signal();self.error=Signal(3);self.error_source=Signal(2)
        self.generations=Signal(128);self.data=Signal(data_bits)
        links=Signal(3);valid=Signal();error=Signal(3);source=Signal(2);gens=Signal(128);data=Signal(data_bits)
        seq=Signal(8);baud=Signal(max=divisor);bit=Signal(max=10);byte=Signal(max=packet_length)
        shift=Signal(10,reset=1023);checksum=Signal(8)
        payload=Array([Constant(0x4b,8),Constant(0x44,8),Constant(version,8),seq,
            Cat(links,Constant(0,5)),Cat(error,source,Constant(0,2),valid),
            *[gens[i:i+8] for i in range(0,128,8)],
            *[data[i:i+8] for i in range(0,data_bits,8)]])
        self.comb += self.tx.eq(Mux(self.busy,shift[0],1))
        self.sync += [self.done.eq(0),
            If(~self.busy,
               If(self.start,self.busy.eq(1),links.eq(self.links),valid.eq(self.valid),error.eq(self.error),source.eq(self.error_source),
                  gens.eq(self.generations),data.eq(self.data),byte.eq(0),bit.eq(0),baud.eq(0),
                  checksum.eq(0x4b),shift.eq((0x4b<<1)|512)))
            .Else(If(baud==divisor-1,baud.eq(0),
                If(bit==9,bit.eq(0),
                    If(byte==packet_length-1,self.busy.eq(0),self.done.eq(1),seq.eq(seq+1))
                    .Elif(byte==packet_length-2,byte.eq(packet_length-1),shift.eq(Cat(Constant(0,1),checksum,Constant(1,1))))
                    .Else(byte.eq(byte+1),checksum.eq(checksum^payload[byte+1]),
                          shift.eq(Cat(Constant(0,1),payload[byte+1],Constant(1,1)))))
                .Else(bit.eq(bit+1),shift.eq(Cat(shift[1:],Constant(1,1)))))
                .Else(baud.eq(baud+1)))
        ]
