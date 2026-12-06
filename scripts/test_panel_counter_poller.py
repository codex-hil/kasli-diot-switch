#!/usr/bin/env python3
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'gateware'))
from migen.sim import run_simulation
from panel_counter_poller import PanelCounterPoller

def trial(mode,counter_count=5):
    words=2*counter_count;stride=16 if counter_count==5 else 32
    dut=PanelCounterPoller(timeout=1600,counter_count=counter_count);writes=[];done=[]
    def master():
        yield dut.start.eq(1);yield;yield dut.start.eq(0)
        for _ in range(1800):
            yield
            if (yield dut.completed):
                done.append(((yield dut.valid),(yield dut.error),(yield dut.data),(yield dut.generations)));return
        raise AssertionError('No bounded completion')
    def peer():
        active=False;generation=[0xffffffff,100,200];pending=[0,0,0]
        while not done:
            yield dut.ack.eq(0);yield dut.err.eq(0)
            if (yield dut.cyc) and not active:
                active=True;adr=(yield dut.adr);assert adr>>10==4
                port=(adr&1023)//stride;reg=adr&(stride-1);assert port<3
                if mode=='noack':yield;continue
                if mode=='buserror':yield dut.err.eq(1)
                else:
                    value=0
                    if (yield dut.we):
                        assert reg==0 and (yield dut.dat_w)==1
                        writes.append(port);pending[port]=3
                    elif reg==0:
                        if pending[port] and mode!='stale':
                            pending[port]-=1
                            if not pending[port]:generation[port]=(generation[port]+1)&0xffffffff
                        value=6 if mode=='rejected' else 2
                    elif reg==1:value=generation[port]
                    elif reg==2:value=counter_count-1 if mode=='badcount' else counter_count
                    elif 4<=reg<4+words:value=0x80000000+port*256+reg
                    else:raise AssertionError(reg)
                    yield dut.dat_r.eq(value);yield dut.ack.eq(1)
            if not (yield dut.cyc):active=False
            yield
    run_simulation(dut,[master(),peer()])
    assert len(done)==1
    valid,error,data,gens=done[0]
    if mode=='ok':
        assert valid and error==0 and writes==[0,1,2],done
        expected=sum((0x80000000+p*256+4+w)<<(32*(p*words+w)) for p in range(3) for w in range(words))
        assert data==expected and gens==(0 | (101<<32) | (201<<64)),done
    else:
        assert not valid and error=={'noack':2,'buserror':1,'badcount':3,'stale':2,'rejected':4}[mode] and data==0,done
    print('PASS snapshot poller',counter_count,mode,'bounded completion, no partial publication')
for count in (5,8,9):
 for mode in ['ok','noack','buserror','badcount','stale','rejected']:trial(mode,count)
