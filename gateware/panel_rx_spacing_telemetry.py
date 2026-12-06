"""KD09/1371B: atomic KD08 body plus three independently valid DEV9 banks."""
from migen import *

class PanelRxSpacingTelemetry(Module):
    def __init__(self, divisor=1085):
        data_bits=4544;packet_length=1371;version=9
        if divisor<2:raise ValueError('Invalid UART divisor')
        self.start=Signal();self.busy=Signal();self.done=Signal();self.tx=Signal(reset=1)
        self.links=Signal(3);self.valid=Signal();self.error=Signal(3);self.error_source=Signal(3)
        self.generations=Signal(224);self.data=Signal(data_bits)
        self.trace_port=Signal(2);self.trace_valid=Signal();self.trace_error=Signal(3);self.trace_first=Signal(6);self.trace_used=Signal(4);self.trace_total=Signal(7);self.trace_next=Signal(6);self.trace_data=Signal(3584)
        self.spacing_valid=Signal(3);self.spacing_errors=Signal(9)
        self.spacing_generations=Signal(96);self.spacing_data=Signal(2304)
        sv=Signal(3);se=Signal(9);sg=Signal(96);sd=Signal(2304)
        tp=Signal(2);tv=Signal();te=Signal(3);tf=Signal(6);tu=Signal(4);tt=Signal(7);tn=Signal(6);td=Signal(3584)
        links=Signal(3);valid=Signal();error=Signal(3);source=Signal(3);gens=Signal(224);data=Signal(data_bits)
        seq=Signal(8);baud=Signal(max=divisor);bit=Signal(max=10);byte=Signal(max=packet_length)
        shift=Signal(10,reset=1023);checksum=Signal(8)
        payload=Array([Constant(0x4b,8),Constant(0x44,8),Constant(version,8),seq,
            Cat(links,Constant(0,5)),Cat(error,source,Constant(0,1),valid),
            *[gens[i:i+8] for i in range(0,224,8)],
            *[data[i:i+8] for i in range(0,data_bits,8)],
            Cat(tp,Constant(0,6)),Cat(te,Constant(0,4),tv),Cat(tf,Constant(0,2)),Cat(tu,Constant(0,4)),Cat(tt,Constant(0,1)),Cat(tn,Constant(0,2)),Constant(0,8),Constant(0,8),
            *[td[i:i+8] for i in range(0,3584,8)],
            *[field for p in range(3) for field in (
                Cat(se[3*p:3*p+3],Constant(0,4),sv[p]),
                Constant(0,8),Constant(0,8),Constant(0,8),
                *[sg[i:i+8] for i in range(32*p,32*p+32,8)],
                *[sd[i:i+8] for i in range(768*p,768*p+768,8)])]])
        self.comb += self.tx.eq(Mux(self.busy,shift[0],1))
        self.sync += [self.done.eq(0),
            If(~self.busy,
               If(self.start,self.busy.eq(1),links.eq(self.links),valid.eq(self.valid),error.eq(self.error),source.eq(self.error_source),
                  sv.eq(self.spacing_valid),se.eq(self.spacing_errors),
                  *[sg[32*p:32*p+32].eq(Mux(self.spacing_valid[p],self.spacing_generations[32*p:32*p+32],0)) for p in range(3)],
                  *[sd[768*p:768*p+768].eq(Mux(self.spacing_valid[p],self.spacing_data[768*p:768*p+768],0)) for p in range(3)],
                  gens.eq(self.generations),data.eq(self.data),tp.eq(self.trace_port),tv.eq(self.trace_valid),te.eq(self.trace_error),tf.eq(self.trace_first),tu.eq(self.trace_used),tt.eq(self.trace_total),tn.eq(self.trace_next),td.eq(self.trace_data),byte.eq(0),bit.eq(0),baud.eq(0),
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
