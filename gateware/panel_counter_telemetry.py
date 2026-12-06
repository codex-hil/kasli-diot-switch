"""SYS UART: KD02/139B, KD03/211B, KD04/235B (8 counters plus fault metadata)."""
from migen import *

class PanelCounterTelemetry(Module):
    def __init__(self, divisor=1085, counter_count=5):
        if counter_count not in (5,8,9):raise ValueError("Counter count must be5,8 or9")
        data_bits=3*64*counter_count;packet_length=19+data_bits//8
        version={5:2,8:3,9:4}[counter_count]
        if divisor<2:raise ValueError('Invalid UART divisor')
        self.start=Signal();self.busy=Signal();self.done=Signal();self.tx=Signal(reset=1)
        self.links=Signal(3);self.valid=Signal();self.error=Signal(3)
        self.generations=Signal(96);self.data=Signal(data_bits)
        links=Signal(3);valid=Signal();error=Signal(3);gens=Signal(96);data=Signal(data_bits)
        seq=Signal(8);baud=Signal(max=divisor);bit=Signal(max=10);byte=Signal(max=packet_length)
        shift=Signal(10,reset=1023);checksum=Signal(8)
        payload=Array([Constant(0x4b,8),Constant(0x44,8),Constant(version,8),seq,
            Cat(links,Constant(0,5)),Cat(error,Constant(0,4),valid),
            *[gens[i:i+8] for i in range(0,96,8)],
            *[data[i:i+8] for i in range(0,data_bits,8)]])
        self.comb += self.tx.eq(Mux(self.busy,shift[0],1))
        self.sync += [self.done.eq(0),
            If(~self.busy,
               If(self.start,self.busy.eq(1),links.eq(self.links),valid.eq(self.valid),error.eq(self.error),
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
