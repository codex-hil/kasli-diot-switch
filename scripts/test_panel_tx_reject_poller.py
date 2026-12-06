#!/usr/bin/env python3
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'gateware'))
from migen.sim import run_simulation
from panel_tx_overflow_poller import PanelTxOverflowPoller

def trial(mode,count):
    dut=PanelTxOverflowPoller(timeout=500,counter_count=count);done=[];writes=[]
    def master():
        yield dut.start.eq(1);yield;yield dut.start.eq(0)
        for _ in range(600):
            yield
            if (yield dut.completed):
                done.append(((yield dut.valid),(yield dut.error),(yield dut.data),(yield dut.generation)));return
        raise AssertionError('No bounded completion')
    def peer():
        active=False;generation=0xffffffff;pending=0;gen_reads=0
        while not done:
            yield dut.ack.eq(0);yield dut.err.eq(0)
            if (yield dut.cyc) and not active:
                active=True;adr=(yield dut.adr);assert adr>>10==6;reg=adr&1023
                assert (yield dut.sel)==15
                if mode=='noack':yield;continue
                if mode=='buserror' or (mode=='latebuserror' and reg==9):yield dut.err.eq(1)
                else:
                    value=0
                    if (yield dut.we):
                        assert reg==0 and (yield dut.dat_w)==1;writes.append(reg);pending=2
                    elif reg==0:
                        if pending and mode!='stale':
                            pending-=1
                            if not pending:generation=(generation+1)&0xffffffff
                        value=6 if mode=='rejected' else 2
                    elif reg==1:
                        gen_reads+=1;value=generation
                        if mode=='changed' and gen_reads==3:value=1
                    elif reg==2:value=count-1 if mode=='badcount' else count
                    elif reg==3:value=0x10001 if mode=='badschema' else 0x10000
                    elif 4<=reg<4+2*count:value=0x80000000+reg
                    else:raise AssertionError(reg)
                    yield dut.dat_r.eq(value);yield dut.ack.eq(1)
            if not (yield dut.cyc):active=False
            yield
    run_simulation(dut,[master(),peer()])
    valid,error,data,generation=done[0]
    if mode=='ok':
        assert valid and error==0 and writes==[0] and generation==0
        assert data==sum((0x80000004+w)<<(32*w) for w in range(2*count))
    else:
        assert not valid and data==0 and generation==0
        assert error=={'noack':2,'buserror':1,'latebuserror':1,'badcount':3,'badschema':3,'stale':2,'rejected':4,'changed':4}[mode]
    print('PASS TX poller',count,mode)
for count in (4,20):
 for mode in ('ok','noack','buserror','latebuserror','badcount','badschema','stale','rejected','changed'):trial(mode,count)
try:PanelTxOverflowPoller(counter_count=3)
except ValueError:pass
else:raise AssertionError('CPU-less panel bank admitted')
