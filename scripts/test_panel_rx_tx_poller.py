#!/usr/bin/env python3
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'gateware'))
from migen.sim import run_simulation
from panel_rx_tx_poller import PanelRxTxPoller
modes=['ok','txlateerror','ok','rxerror','txnoack','ok']
dut=PanelRxTxPoller(timeout=900);state={'phase':-1,'done':False};results=[];writes=[]
def master():
    saved=None
    for phase,mode in enumerate(modes):
        state['phase']=phase
        yield dut.start.eq(1);yield;yield dut.start.eq(0)
        for _ in range(2100):
            yield
            # No two masters may drive the physical bus at the same time.
            assert not ((yield dut.rx.cyc) and (yield dut.tx.cyc))
            if (yield dut.completed):break
        else:raise AssertionError('Unbounded combined acquisition')
        current=((yield dut.rx_data),(yield dut.tx_data),(yield dut.rx_generations),(yield dut.tx_generation))
        valid=(yield dut.valid);error=(yield dut.error);source=(yield dut.error_source)
        if mode=='ok':
            assert valid and error==0 and source==0
            expected_rx=sum((phase*1000+p*100+4+w)<<(32*(p*18+w)) for p in range(3) for w in range(18))
            expected_tx=sum((phase*1000+604+w)<<(32*w) for w in range(8))
            assert current[:2]==(expected_rx,expected_tx)
            assert [x[1:] for x in writes if x[0]==phase]==[(4,0),(4,32),(4,64),(6,0)]
            saved=current
        else:
            assert not valid and current==saved, 'Partial or stale publication on failure'
            assert (source,error)=={'txlateerror':(2,1),'rxerror':(1,1),'txnoack':(2,2)}[mode]
        results.append(mode);yield;yield
    state['done']=True

def peer():
    active=False;gens={(4,p):0xffffffff for p in range(3)};gens[(6,0)]=0xffffffff
    while not state['done']:
        yield dut.ack.eq(0);yield dut.err.eq(0)
        if (yield dut.cyc) and not active:
            active=True;adr=(yield dut.adr);dev=adr>>10;reg=adr&1023
            assert dev in (4,6)
            p=reg//32 if dev==4 else 0;reg=reg%32 if dev==4 else reg
            phase=state['phase'];mode=modes[phase]
            if mode=='txnoack' and dev==6:yield;continue
            if (mode=='txlateerror' and dev==6 and reg==9) or (mode=='rxerror' and dev==4):
                yield dut.err.eq(1)
            else:
                value=0
                if (yield dut.we):
                    assert reg==0 and (yield dut.dat_w)==1 and (yield dut.sel)==15
                    writes.append((phase,dev,p*32));gens[(dev,p)]=(gens[(dev,p)]+1)&0xffffffff
                elif reg==0:value=2
                elif reg==1:value=gens[(dev,p)]
                elif reg==2:value=9 if dev==4 else 4
                elif reg==3:value=0x10000
                elif reg>=4:value=phase*1000+(p*100 if dev==4 else 600)+reg
                else:raise AssertionError(reg)
                yield dut.dat_r.eq(value);yield dut.ack.eq(1)
        if not (yield dut.cyc):active=False
        yield
run_simulation(dut,[master(),peer()])
assert results==modes
print('PASS combined RX/TX: success, TX late failure retention, recovery, RX failure attribution, TX timeout, recovery; exclusive ordered bus and atomic publication')
