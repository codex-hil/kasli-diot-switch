"""SYS-domain Wishbone master for coherent, generation-qualified RX snapshots.

Five words/default use16-word bank strides; eight/nine words use32.
Nine words mean eight counters plus one first-fault metadata word.
Only writes DEV4 per-port snapshot requests. No forwarding/configuration writes.
A failed acquisition never publishes partially acquired counters.
"""
from migen import *

class PanelCounterPoller(Module):
    def __init__(self, timeout=1250000, counter_count=5):
        if counter_count not in (5,8,9):raise ValueError("Counter count must be5,8 or9")
        words=2*counter_count;stride=16 if counter_count==5 else 32
        if timeout < 32:raise ValueError('Timeout too small')
        self.start=Signal();self.busy=Signal();self.valid=Signal();self.completed=Signal()
        self.error=Signal(3);self.data=Signal(3*64*counter_count);self.generations=Signal(96)
        self.cyc=Signal();self.stb=Signal();self.we=Signal();self.adr=Signal(18)
        self.dat_w=Signal(32);self.sel=Signal(4);self.dat_r=Signal(32)
        self.ack=Signal();self.err=Signal()
        port=Signal(2);word=Signal(max=words);response=Signal(32);before=Signal(32)
        shadow=Array(Signal(32,name=f'counter_word{i}') for i in range(3*words))
        gens=Array(Signal(32,name=f'generation{i}') for i in range(3))
        timer=Signal(max=timeout+1);expired=Signal()
        self.comb += expired.eq(timer==timeout)
        self.sync += [self.completed.eq(0),If(self.busy,If(timer<timeout,timer.eq(timer+1))).Else(timer.eq(0))]
        self.submodules.fsm=fsm=FSM(reset_state='IDLE')
        self.comb += [self.busy.eq(~fsm.ongoing('IDLE')),self.sel.eq(15)]
        def act(name,*actions):
            fsm.act(name,If(expired,NextValue(self.error,2),NextState('FAILED')).Else(*actions))
        def transfer(name,register,write,nextstate):
            act(name,self.cyc.eq(1),self.stb.eq(1),self.we.eq(write),
                self.adr.eq(4096+port*stride+register),self.dat_w.eq(1 if write else 0),
                If(self.err,NextValue(self.error,1),NextState('FAILED'))
                .Elif(self.ack,NextValue(response,self.dat_r),NextState(name+'_GAP')))
            act(name+'_GAP',NextState(nextstate))
        fsm.act('IDLE',If(self.start,NextValue(port,0),NextValue(word,0),
            NextValue(self.valid,0),NextValue(self.error,0),NextState('BASE')))
        transfer('BASE',1,False,'SAVE_BASE')
        act('SAVE_BASE',NextValue(before,response),NextState('REQUEST'))
        transfer('REQUEST',0,True,'STATUS')
        transfer('STATUS',0,False,'CHECK_STATUS')
        act('CHECK_STATUS',If(response[2],NextValue(self.error,4),NextState('FAILED'))
            .Elif((response&3)==2,NextState('GEN')).Else(NextState('STATUS')))
        transfer('GEN',1,False,'CHECK_GEN')
        act('CHECK_GEN',If(response==before,NextState('STATUS'))
            .Else(NextValue(gens[port],response),NextState('COUNT')))
        transfer('COUNT',2,False,'CHECK_COUNT')
        act('CHECK_COUNT',If(response!=counter_count,NextValue(self.error,3),NextState('FAILED'))
            .Else(NextValue(word,0),NextState('DATA')))
        transfer('DATA',4+word,False,'SAVE_DATA')
        act('SAVE_DATA',NextValue(shadow[port*words+word],response),
            If(word==words-1,NextState('NEXT_PORT')).Else(NextValue(word,word+1),NextState('DATA')))
        act('NEXT_PORT',If(port==2,NextValue(self.data,Cat(*shadow)),
            NextValue(self.generations,Cat(*gens)),NextValue(self.valid,1),
            NextValue(self.completed,1),NextState('IDLE'))
            .Else(NextValue(port,port+1),NextState('BASE')))
        fsm.act('FAILED',NextValue(self.valid,0),NextValue(self.completed,1),NextState('IDLE'))
