#!/usr/bin/env python3
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'gateware'))
from migen.sim import run_simulation
from panel_progress_pipeline import PanelProgressPipeline
from decode_panel_progress import decode
def tx_values(phase):
    values=[0]*20
    for p in range(4):values[p]=values[4+3*p]=100+phase
    values[16]=0x800a0000002e002d
    return values
def progress_values(phase,port):return [0x100000000+1000+phase,100+port,20,2,10,1,1,5]
modes=['ok','p1error','ok','rxerror','p2noack','ok']
top=PanelProgressPipeline(timeout=900,divisor=4);dut=top.collector; samples=[];completions=[];state={'phase':-1,'done':False};results=[];writes=[]
def master():
    saved=None
    for phase,mode in enumerate(modes):
        state['phase']=phase
        yield top.start.eq(1);yield;yield top.start.eq(0)
        for _ in range(3500):
            yield
            # No two masters may drive the physical bus at the same time.
            assert sum([(yield dut.base.cyc),(yield dut.progress0.cyc),(yield dut.progress1.cyc),(yield dut.progress2.cyc)])<=1
            if (yield dut.completed):break
        else:raise AssertionError('Unbounded combined acquisition')
        current=((yield dut.data),(yield dut.generations))
        valid=(yield dut.valid);error=(yield dut.error);source=(yield dut.error_source)
        if mode=='ok':
            assert valid and error==0 and source==0
            expected_rx=sum((phase*1000+p*100+4+w if w<16 else 0)<<(32*(p*18+w)) for p in range(3) for w in range(18))
            expected_tx=sum(v<<(64*i) for i,v in enumerate(tx_values(phase)))
            expected_progress=sum(v<<(64*(8*p+i)) for p in range(3) for i,v in enumerate(progress_values(phase,p)))
            assert current[0]==expected_rx+(expected_tx<<1728)+(expected_progress<<3008)
            assert [x[1:] for x in writes if x[0]==phase]==[(4,0),(4,32),(4,64),(6,0),(7,0),(7,32),(7,64)]
            saved=current
        else:
            assert not valid and current==saved, 'Partial or stale publication on failure'
            assert (source,error)=={'p1error':(4,1),'rxerror':(1,1),'p2noack':(5,2)}[mode]
        results.append(mode)
        # During the packet, a new request must not start another acquisition.
        for cycle in range(24300):
            if cycle==10:yield top.start.eq(1)
            if cycle==12:yield top.start.eq(0)
            yield
            assert not (yield dut.busy), 'Busy UART admitted a collector request'
            if (yield top.packet_done):break
        else:raise AssertionError('UART did not finish')
        yield;yield
    state['done']=True

def peer():
    active=False;gens={(4,p):0xffffffff for p in range(3)};gens[(6,0)]=0xffffffff;gens.update({(7,p):0xffffffff for p in range(3)})
    while not state['done']:
        yield dut.ack.eq(0);yield dut.err.eq(0)
        if (yield dut.cyc) and not active:
            active=True;adr=(yield dut.adr);dev=adr>>10;reg=adr&1023
            assert dev in (4,6,7)
            p=reg//32 if dev!=6 else 0;reg=reg%32 if dev!=6 else reg
            phase=state['phase'];mode=modes[phase]
            if mode=='p2noack' and dev==7 and p==2:yield;continue
            if (mode=='p1error' and dev==7 and p==1 and reg==9) or (mode=='rxerror' and dev==4):
                yield dut.err.eq(1)
            else:
                value=0
                if (yield dut.we):
                    assert reg==0 and (yield dut.dat_w)==1 and (yield dut.sel)==15
                    writes.append((phase,dev,p*32));gens[(dev,p)]=(gens[(dev,p)]+1)&0xffffffff
                elif reg==0:value=2
                elif reg==1:value=gens[(dev,p)]
                elif reg==2:value={4:9,6:20,7:8}[dev]
                elif reg==3:value=0x10000
                elif dev==6 and 4<=reg<44:value=(tx_values(phase)[(reg-4)//2]>>(32*((reg-4)%2)))&0xffffffff
                elif dev==7 and 4<=reg<20:value=(progress_values(phase,p)[(reg-4)//2]>>(32*((reg-4)%2)))&0xffffffff
                elif dev==4 and reg in (20,21):value=0
                elif reg>=4:value=phase*1000+(p*100 if dev==4 else 600)+reg
                else:raise AssertionError(reg)
                yield dut.dat_r.eq(value);yield dut.ack.eq(1)
        if not (yield dut.cyc):active=False
        yield
def monitor():
    while not state['done']:
        samples.append((yield top.tx))
        if (yield dut.completed):completions.append(state['phase'])
        yield
run_simulation(top,[master(),peer(),monitor()])
assert results==modes
assert completions==list(range(6)),completions
received=[];i=1
while i+40<len(samples):
    if samples[i-1]==1 and samples[i]==0:
        assert samples[i+2+36]==1
        received.append(sum(samples[i+2+4*(b+1)]<<b for b in range(8)));i+=40
    else:i+=1
assert len(received)==6*603,len(received)
for phase,mode in enumerate(modes):
    record=decode(bytes(received[603*phase:603*(phase+1)]))
    assert record['sequence']==phase
    if mode=='ok':
        assert record['valid'] and record['error_source']==0
        expected=tx_values(phase)[:4]
        assert record['tx_overflow']==expected
        for p,row in enumerate(record['tx_progress']):assert list(row['counters'].values())==progress_values(phase,p)
    else:
        assert not record['valid'] and record['tx_overflow'] is None
        assert all(b['counters'] is None for b in record['banks'])
        assert record['error_source']=={'rxerror':1,'p1error':4,'p2noack':5}[mode]
        assert all(p['counters'] is None for p in record['tx_progress'])
print('PASS connected seven-bank collector -> KD07 UART -> decoder: six packets, bus exclusivity, busy refusal, error suppression and recovery')
