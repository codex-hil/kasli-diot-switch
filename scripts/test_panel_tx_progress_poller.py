#!/usr/bin/env python3
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'gateware'))
from migen.sim import run_simulation
from panel_tx_progress_poller import PanelTxProgressPoller

def trial(mode,port):
    count=8
    dut=PanelTxProgressPoller(timeout=500,port_index=port);done=[];writes=[]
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
                active=True;adr=(yield dut.adr);assert adr>>10==7;reg=(adr&1023)-32*port;assert 0<=reg<32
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
    print('PASS TX progress poller',port,mode)
for port in range(3):
 for mode in ('ok','noack','buserror','latebuserror','badcount','badschema','stale','rejected','changed'):trial(mode,port)
for invalid in (-1,3,True,'0'):
 try:PanelTxProgressPoller(port_index=invalid)
 except ValueError:pass
 else:raise AssertionError('Invalid physical port admitted')
# A failed second acquisition must never publish partial new words over old data.
dut=PanelTxProgressPoller(timeout=500,port_index=2);done=[];phase=[0]
def repeated_master():
 for index in range(2):
  phase[0]=index
  yield dut.start.eq(1);yield;yield dut.start.eq(0)
  for _ in range(600):
   yield
   if (yield dut.completed):
    done.append(((yield dut.valid),(yield dut.error),(yield dut.data),(yield dut.generation)))
    break
  else:raise AssertionError('Repeated acquisition did not complete')
  for _ in range(3):yield
 assert done[0][0]==1 and done[0][1]==0
 assert done[1][0]==0 and done[1][1]==1 and done[1][2:]==done[0][2:]
def repeated_peer():
 active=False;generation=0
 while len(done)<2:
  yield dut.ack.eq(0);yield dut.err.eq(0)
  if (yield dut.cyc) and not active:
   active=True;reg=(yield dut.adr)-7168-64;assert 0<=reg<32
   if phase[0] and reg==9:yield dut.err.eq(1)
   else:
    value=0
    if (yield dut.we):assert reg==0;generation+=1
    elif reg==0:value=2
    elif reg==1:value=generation
    elif reg==2:value=8
    elif reg==3:value=0x10000
    else:value=1000*phase[0]+reg
    yield dut.dat_r.eq(value);yield dut.ack.eq(1)
  if not (yield dut.cyc):active=False
  yield
run_simulation(dut,[repeated_master(),repeated_peer()])
print('PASS TX progress poller failure retains prior complete payload/generation with valid0')
