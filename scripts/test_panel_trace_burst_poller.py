import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'gateware'))
from migen.sim import run_simulation
from panel_trace_burst_poller import PanelTraceBurstPoller

def trial(mode):
 m=PanelTraceBurstPoller(timeout=800,port_index=0);done=[];phase=[0];total=64 if mode=='edge' else 11;starts=(60,) if mode=='edge' else (0,8)
 def master():
  for start in starts:
   yield m.start_index.eq(start);yield m.start.eq(1);yield;yield m.start.eq(0)
   for _ in range(10000):
    yield
    if (yield m.completed):
     done.append(((yield m.valid),(yield m.error),(yield m.data),(yield m.first_index),(yield m.row_count),(yield m.total_count),(yield m.next_index)));break
   else:raise AssertionError('No bounded burst completion')
   if mode!='ok':return
   for _ in range(3):yield
  phase[0]=1
 def peer():
  active=False;idx=0;tid=1;count=total
  while len(done)<(2 if mode=='ok' else 1):
   yield m.ack.eq(0);yield m.err.eq(0)
   if (yield m.cyc) and not active:
    active=True;reg=(yield m.adr)&1023
    if mode=='bus' and idx==3 and reg==20:yield m.err.eq(1)
    else:
     session=2 if mode=='session' and idx>=3 else 1
     count=12 if mode=='metadata' and idx>=3 else total
     if (yield m.we):
      if reg==1:idx=(yield m.dat_w)
      elif reg==0 and (yield m.dat_w)==2:tid+=1
      value=0
     else:
      bits=(idx+1)|(134<<64)|(135<<80)|(idx<<128)|((4 if idx==10 else 1)<<160)|(idx<<256)|(count<<262)|(count<<269)|(1<<277)|(tid<<288)|(idx<<320)|(tid<<328)|(session<<360)
      if reg==0:value=6
      elif reg==2:value=session
      elif reg==3:value=0
      elif reg==4:value=0x10000
      elif reg==5:value=14
      else:value=(bits>>(32*(reg-8)))&0xffffffff
     yield m.dat_r.eq(value);yield m.ack.eq(1)
   if not (yield m.cyc):active=False
   yield
 run_simulation(m,[master(),peer()])
 if mode=='edge':assert done[0][0] and done[0][3:]==(60,4,64,0) and done[0][2]>>(4*448)==0
 elif mode=='ok':
  assert done[0][0] and done[0][3:]==(0,8,11,8)
  assert done[1][0] and done[1][3:]==(8,3,11,0) and done[1][2]>>(3*448)==0
 else:assert not done[0][0] and done[0][1]==(1 if mode=='bus' else 4)
 print('PASS burst',mode)
for mode in ('ok','bus','session','metadata','edge'):trial(mode)
