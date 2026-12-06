#!/usr/bin/env python3
"""Synthetic CSR peer; combined all-or-nothing collector and bus arbitration."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'gateware'))
from migen.sim import run_simulation
from panel_progress_poller import PanelProgressPoller
m=PanelProgressPoller(timeout=500);state={'phase':0,'done':False};writes=[];modes=['ok','p1error','p2noack','rxerror','txerror','ok']
children=[m.base,m.progress0,m.progress1,m.progress2]
def master():
 saved=None
 for phase,mode in enumerate(modes):
  state['phase']=phase;yield m.start.eq(1);yield;yield m.start.eq(0)
  for _ in range(3200):
   yield
   flags=[]
   for child in children:flags.append((yield child.cyc))
   assert sum(flags)<=1,'Multiple bus masters'
   if (yield m.completed):break
  else:raise AssertionError('Collector unbounded')
  current=((yield m.data),(yield m.generations))
  if mode=='ok':
   assert (yield m.valid) and (yield m.error)==0 and (yield m.error_source)==0
   rx=[phase*10000+p*100+reg for p in range(3) for reg in range(4,22)]
   tx=[phase*10000+600+reg for reg in range(4,44)]
   progress=[phase*10000+700+p*100+reg for p in range(3) for reg in range(4,20)]
   assert current[0]==sum(v<<(32*i) for i,v in enumerate(rx+tx+progress))
   assert [x[1:] for x in writes if x[0]==phase]==[(4,0),(4,32),(4,64),(6,0),(7,0),(7,32),(7,64)]
   saved=current
  else:
   assert not (yield m.valid) and current==saved,'Partial new publication'
   assert ((yield m.error_source),(yield m.error))=={'p1error':(4,1),'p2noack':(5,2),'rxerror':(1,1),'txerror':(2,1)}[mode]
  for _ in range(3):yield
 state['done']=True
 print('PASS KD07 collector six acquisitions, all-or-nothing publication, seven-bank order, single bus master, progress/base failures and recovery')
def peer():
 active=False;gens={(4,p):0xffffffff for p in range(3)};gens[(6,0)]=0xffffffff
 gens.update({(7,p):0xffffffff for p in range(3)})
 while not state['done']:
  yield m.ack.eq(0);yield m.err.eq(0)
  if (yield m.cyc) and not active:
   active=True;adr=(yield m.adr);dev=adr>>10;reg=adr&1023;assert dev in (4,6,7)
   p=reg//32 if dev!=6 else 0;reg=reg%32 if dev!=6 else reg
   phase=state['phase'];mode=modes[phase]
   if mode=='p2noack' and dev==7 and p==2:yield;continue
   if (mode=='p1error' and dev==7 and p==1 and reg==9) or (mode=='rxerror' and dev==4) or (mode=='txerror' and dev==6):yield m.err.eq(1)
   else:
    value=0
    if (yield m.we):
     assert reg==0 and (yield m.dat_w)==1;writes.append((phase,dev,p*32));gens[dev,p]=(gens[dev,p]+1)&0xffffffff
    elif reg==0:value=2
    elif reg==1:value=gens[dev,p]
    elif reg==2:value={4:9,6:20,7:8}[dev]
    elif reg==3:value=0x10000
    else:value=phase*10000+({4:p*100,6:600,7:700+p*100}[dev])+reg
    yield m.dat_r.eq(value);yield m.ack.eq(1)
  if not (yield m.cyc):active=False
  yield
run_simulation(m,[master(),peer()])
