import sys,json
from pathlib import Path
from functools import reduce
from operator import xor
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'gateware'))
from migen.sim import run_simulation
from panel_rx_spacing_telemetry import PanelRxSpacingTelemetry
from decode_panel_progress import decode as decode7
from decode_panel_rx_spacing import decode,StreamDecoder, LENGTH
R=Path(__file__).resolve().parents[1]
record=json.loads((R/'evidence/kd07-max80k-source25-v1-2026-10-24/results/max-80k/receiver.json').read_text())['stable_snapshots']['before']['fpga'];raw=bytes.fromhex(record['raw_hex'])
base=None
for i in range(len(raw)-602):
 if raw[i:i+3]==b'KD\x07':
  try:
   if decode7(raw[i:i+603])['valid']:base=raw[i:i+603];break
  except ValueError:pass
assert base is not None
rows=json.loads((R/'evidence/switch-trace-wishbone-2026-10-25/wishbone-replies.json').read_text())[:8]
trace=sum(w<<(448*i+32*j) for i,row in enumerate(rows) for j,w in enumerate(row))
def trial(divisor):
 m=PanelRxSpacingTelemetry(divisor);samples=[];done=[]
 spacing=sum(((p+1)*100+i if i!=11 else 0)<<(768*p+64*i) for p in range(3) for i in range(12))
 def proc():
  yield m.data.eq(int.from_bytes(base[34:602],'little'));yield m.generations.eq(int.from_bytes(base[6:34],'little'));yield m.links.eq(7);yield m.valid.eq(1)
  yield m.trace_port.eq(1);yield m.trace_valid.eq(1);yield m.trace_first.eq(0);yield m.trace_used.eq(8);yield m.trace_total.eq(11);yield m.trace_next.eq(8);yield m.trace_data.eq(trace)
  yield m.spacing_valid.eq(5);yield m.spacing_errors.eq(2<<3);yield m.spacing_generations.eq(11|(22<<32)|(33<<64));yield m.spacing_data.eq(spacing)
  yield m.start.eq(1);yield;yield m.start.eq(0);second=False
  for cycle in range(LENGTH*10*divisor*2+100):
   samples.append((yield m.tx))
   if cycle==40:
    yield m.spacing_valid.eq(2);yield m.spacing_errors.eq(1|(4<<6));yield m.spacing_generations.eq(44<<32);yield m.spacing_data.eq(spacing+1);yield m.data.eq(0);yield m.valid.eq(0);yield m.error.eq(2);yield m.error_source.eq(5);yield m.trace_data.eq(0);yield m.trace_valid.eq(0);yield m.trace_error.eq(2);yield m.start.eq(1)
   if cycle==42:yield m.start.eq(0)
   if (yield m.done):
    done.append(cycle)
    if not second:yield m.start.eq(1);second=True
   elif second:yield m.start.eq(0)
   yield
 run_simulation(m,proc());received=[];i=1
 while i+10*divisor<len(samples):
  if samples[i-1]==1 and samples[i]==0:
   assert samples[i+divisor//2+9*divisor]==1
   received.append(sum(samples[i+divisor//2+(b+1)*divisor]<<b for b in range(8)));i+=10*divisor
  else:i+=1
 assert len(received)==2*LENGTH and len(done)==2
 first=bytes(received[:LENGTH]);a=decode(first);b=decode(bytes(received[LENGTH:]));assert a['valid'] and len(a['trace']['rows'])==8 and a['trace']['rows'][0]['session']==1
 assert not b['valid'] and b['trace']['rows'] is None and not b['trace']['valid'] and b['trace']['error']==2
 assert [x['valid'] for x in a['rx_spacing']]==[True,False,True]
 assert a['rx_spacing'][0]['generation']==11 and a['rx_spacing'][2]['generation']==33
 assert a['rx_spacing'][0]['values']['raw_eofs']==100
 assert a['rx_spacing'][2]['values']['pairs']==302
 assert a['rx_spacing'][1]['values'] is None and a['rx_spacing'][1]['generation']==0
 assert [x['valid'] for x in b['rx_spacing']]==[False,True,False]
 assert b['rx_spacing'][1]['generation']==44 and b['rx_spacing'][1]['values']['raw_eofs']==200
 for offset in (602,603,605,608,610+56+45,1059,1060,1166,1362):
  bad=bytearray(first);bad[offset]^=8 if offset==603 else 128;bad[-1]=reduce(xor,bad[:-1],0)
  try:decode(bad)
  except ValueError:pass
  else:raise AssertionError(('Bad trace header accepted',offset))
 independent=bytearray(first);independent[5]=2|(5<<3);independent[-1]=reduce(xor,independent[:-1],0)
 value=decode(independent);assert not value['valid'] and value['trace']['valid'] and len(value['trace']['rows'])==8
 independent=bytearray(first);independent[603]=2;independent[-1]=reduce(xor,independent[:-1],0)
 value=decode(independent);assert value['valid'] and value['trace']['rows'] is None
 bad=bytearray(first);bad[1100]^=1
 stream=StreamDecoder();assert stream.feed(b'noise'+bad+first)==[a] and stream.bad_packets>0
 for wrong in (first[:-1],first+bytes(1),bytes([0])*LENGTH):
  try:decode(wrong)
  except ValueError:pass
  else:raise AssertionError('Wrong length/version accepted')
 stream=StreamDecoder();out=[]
 for i in range(0,len(first),7):out+=stream.feed(first[i:i+7])
 assert out==[a]
 print('PASS KD09 UART sampledbytes/hostdecode/atomicbusy/error/resync divisor',divisor)
for divisor in (4,7):trial(divisor)
