import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'gateware'))
from migen.sim import run_simulation
from panel_rx_spacing_pipeline import PanelRxSpacingPipeline
from decode_panel_rx_spacing import decode
modes=['ok','spacingbus','tracebus','basebus','ok'];top=PanelRxSpacingPipeline(timeout=900,divisor=4,port_index=1);dut=top.collector;done=[];samples=[];state={'phase':0,'stop':False}
def master():
 for phase,mode in enumerate(modes):
  state['phase']=phase;yield top.links.eq(7);yield top.start.eq(1);yield;yield top.start.eq(0)
  for _ in range(16000):
   yield
   assert not ((yield dut.base.counters.cyc) and (yield dut.base.trace.cyc))
   if (yield dut.completed):break
  else:raise AssertionError('Unbounded combined collection')
  assert bool((yield dut.valid))==(mode!='basebus')
  assert bool((yield dut.trace_valid))==(mode!='tracebus')
  done.append(phase)
  for j in range(55000):
   if j==10:yield top.start.eq(1)
   if j==12:yield top.start.eq(0)
   yield
   assert not (yield dut.busy),'UART busy started another collection'
   if (yield top.packet_done):break
  else:raise AssertionError('UART timeout')
  yield;yield
 state['stop']=True
def peer():
 active=False;gens={(4,p):0 for p in range(3)};gens[(6,0)]=0;gens.update({(dev,p):0 for dev in (7,9) for p in range(3)});idx=0;tid=1
 while not state['stop']:
  yield dut.ack.eq(0);yield dut.err.eq(0)
  if (yield dut.cyc) and not active:
   active=True;adr=(yield dut.adr);dev=adr>>10;reg=adr&1023;port=reg//32 if dev!=6 else 0;reg=reg%32 if dev!=6 else reg;mode=modes[state['phase']]
   assert dev in (4,6,7,8,9)
   if (mode=='spacingbus' and dev==9 and port==1) or (mode=='basebus' and dev==4) or (mode=='tracebus' and dev==8 and idx==3 and reg==20):yield dut.err.eq(1)
   else:
    value=0
    if dev==8:
     assert port==1
     if (yield dut.we):
      if reg==1:idx=(yield dut.dat_w)
      elif reg==0 and (yield dut.dat_w)==2:tid+=1
      else:raise AssertionError(reg)
     else:
      bits=(idx+1)|(idx<<128)|((4 if idx==10 else 1)<<160)|(idx<<256)|(11<<262)|(11<<269)|(1<<277)|(tid<<288)|(idx<<320)|(tid<<328)|(1<<360)
      value={0:6,2:1,3:0,4:0x10000,5:14}.get(reg,(bits>>(32*max(0,reg-8)))&0xffffffff)
    elif (yield dut.we):gens[(dev,port)]+=1
    elif reg==0:value=2
    elif reg==1:value=gens[(dev,port)]
    elif reg==2:value={4:9,6:20,7:8,9:12}[dev]
    elif reg==3:value=0x10000
    elif dev in (7,9) and reg==4:value=100000+state['phase']
    yield dut.dat_r.eq(value);yield dut.ack.eq(1)
  if not (yield dut.cyc):active=False
  yield
def monitor():
 while not state['stop']:
  samples.append((yield top.tx));yield
run_simulation(top,[master(),peer(),monitor()]);received=[];i=1
while i+40<len(samples):
 if samples[i-1]==1 and samples[i]==0:
  assert samples[i+38]==1;received.append(sum(samples[i+2+4*(b+1)]<<b for b in range(8)));i+=40
 else:i+=1
assert len(received)==5*1371,len(received)
for phase,mode in enumerate(modes):
 r=decode(bytes(received[phase*1371:(phase+1)*1371]));assert r['sequence']==phase
 assert [x['valid'] for x in r['rx_spacing']]==([True,False,True] if mode=='spacingbus' else [True]*3)
 assert r['valid']==(mode!='basebus') and r['trace']['valid']==(mode!='tracebus')
 if mode!='tracebus':assert (r['trace']['first'],r['trace']['used'],r['trace']['next_index'])==[(0,8,8),(8,3,0),(0,8,8),(0,8,8),(8,3,0)][phase]
 else:assert r['trace']['rows'] is None
print('PASS connected KD09 pipeline5packets: sharedbus,8+3,traceerror/baseerror,rotate/resetindex,busy,UARTdecode')
