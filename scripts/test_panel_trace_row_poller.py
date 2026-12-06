#!/usr/bin/env python3
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'gateware'))
from migen.sim import run_simulation
from panel_trace_row_poller import PanelTraceRowPoller

def trial(mode,port,repeat=False):
 dut=PanelTraceRowPoller(timeout=800,port_index=port);done=[];writes=[];phase=[0];phases=('ok',mode) if repeat else (mode,)
 def master():
  for iteration in range(len(phases)):
   phase[0]=iteration
   yield dut.requested_index.eq(1);yield dut.start.eq(1);yield;yield dut.start.eq(0)
   for _ in range(900):
    yield
    if (yield dut.completed):
     done.append(((yield dut.valid),(yield dut.error),(yield dut.data),(yield dut.index),(yield dut.session),(yield dut.transaction)));break
   else:raise AssertionError('No bounded completion')
   for _ in range(3):yield
 def peer():
  active=False;fresh=False;session=phases[0]!='no_session'
  while len(done)<len(phases):
   mode=phases[phase[0]]
   yield dut.ack.eq(0);yield dut.err.eq(0)
   if (yield dut.cyc) and not active:
    active=True;adr=(yield dut.adr);reg=(adr&1023)-32*port;assert adr>>10==8 and 0<=reg<32
    if mode=='noack':yield;continue
    if mode=='buserror' or (mode=='latebuserror' and reg==20):yield dut.err.eq(1)
    else:
     if (yield dut.we):
      value=(yield dut.dat_w);writes.append((reg,value))
      if reg==0 and value==1:session=True
      elif reg==0 and value==2:fresh=True
      elif reg==1:assert value==1
      else:raise AssertionError((reg,value))
      response=0
     else:
      tid=1 if not fresh or mode=='stale' else 2
      bits=(10 | (134<<64)|(135<<80)|(4<<160)|(1<<256)|(2<<262)|(2<<269)|(1<<277)|(2<<288)|(1<<320)|(tid<<328)|(123<<360))
      if mode=='badindex' and fresh:bits^=1<<320
      if mode=='reserved' and fresh:bits|=1<<424
      words=[(bits>>(32*i))&0xffffffff for i in range(14)]
      if reg==0:response=(6 if session else 0)
      elif reg==2:response=124 if mode=='changed' and fresh else 123
      elif reg==3:response=0
      elif reg==4:response=0 if mode=='schema' else 0x10000
      elif reg==5:response=13 if mode=='count' else 14
      elif 8<=reg<=21:response=words[reg-8]
      else:raise AssertionError(reg)
      if reg==0 and mode=='rejected':response|=8
      if reg==0 and fresh and mode=='busy':response=5
      if reg==0 and fresh and mode=='sourceerror':response=54
     yield dut.dat_r.eq(response);yield dut.ack.eq(1)
   if not (yield dut.cyc):active=False
   yield
 run_simulation(dut,[master(),peer()])
 valid,error,data,index,session,transaction=done[-1]
 if repeat:
  assert done[0][0]==1 and not valid and error==1 and done[-1][2:]==done[0][2:]
  print('PASS trace poller atomic old payload retained',port);return
 if mode in ('ok','no_session'):
  assert valid and error==0 and index==1 and session==123 and transaction==2
  assert (data>>328)&0xffffffff==2
  assert (0,2) in writes
  if mode=='no_session':assert (0,1) in writes
 else:
  assert not valid and data==0 and session==0 and transaction==0
  assert error=={'noack':2,'buserror':1,'latebuserror':1,'schema':3,'count':3,'stale':4,'changed':4,'badindex':4,'reserved':4,'rejected':4,'busy':2,'sourceerror':5}[mode],(mode,error)
 print('PASS trace row poller',port,mode)
for port in range(3):
 for mode in ('ok','no_session','noack','buserror','latebuserror','schema','count','stale','changed','badindex','reserved','rejected','busy','sourceerror'):trial(mode,port)

for port in range(3):trial('latebuserror',port,repeat=True)
