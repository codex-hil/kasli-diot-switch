#!/usr/bin/env python3
"""Control history observation never overrides ordinary lossless grading."""
import json,tempfile,copy
from pathlib import Path
from types import SimpleNamespace
from functools import reduce
from operator import xor
from kd08_trace_pressure_backend import TraceControlBackend
from decode_panel_trace import StreamDecoder
from afxdp_fanin_contract import plan,conservation
root=Path(__file__).resolve().parents[1]
cap=json.loads((root/'evidence/panel3-kd08-smoke-v2-2026-10-25/results/final-ready-window0.json').read_text())
raw=bytes.fromhex(cap['raw_hex']);offset=0;clean=[]
for _ in range(2):
 at=raw.find(b'KD\x08',offset);assert at>=0;clean.append(raw[at:at+1059]);offset=at+1059
trace=bytes(int(x) for x in (root/'evidence/kd08-mixed-2026-10-25/uart_bytes.txt').read_text().split())
for mode in ('unfrozen','frozen','unexplained_error','partial_frozen','wrong_profile'):
 with tempfile.TemporaryDirectory() as d:
  packets=[]
  for i,p in enumerate(clean):
   if mode in ('frozen','partial_frozen'):p=p[:602]+trace[1059*i+602:1059*i+1058]+b'\0'
   if mode=='unexplained_error':p=bytearray(p);p[603]=2
   p=bytearray(p);p[-1]=reduce(xor,p[:-1],0);packets.append(bytes(p))
  wire=b''.join(packets[:1] if mode=='partial_frozen' else packets)
  capture=dict(version=8,status='VALID_COUNTER_PACKETS',raw_hex=wire.hex(),packets=StreamDecoder().feed(wire))
  b=TraceControlBackend.__new__(TraceControlBackend);b.uart_version=8;b.p={'profile':'fanin-overload-100' if mode=='wrong_profile' else 'fanin-control-20k-100'};b.directory=Path(d);b.base=root/'scripts'
  b.receiver=SimpleNamespace(transcript=SimpleNamespace(owned=7,deadline=50_000_000_000),until=lambda *args:None);b.now=lambda:30_000_000_000;b.attached=lambda owned:True
  saved={};b.save=lambda name,obj:saved.__setitem__(name,obj)
  def tool(args,timeout):
   assert timeout==12 and args[args.index('--duration')+1]=='10'
   Path(args[args.index('--output')+1]).write_text(json.dumps(capture));return ''
  b.tool=tool
  try:b.wait_finished()
  except ValueError:assert mode in ('unexplained_error','partial_frozen','wrong_profile')
  else:
   assert mode in ('unfrozen','frozen')
   assert saved['history-observation.json']['status']==('NO_FROZEN_HISTORY_DURING_CAPTURE' if mode=='unfrozen' else 'COMPLETE_FROZEN_HISTORY_CAPTURED')
   assert ('history-assembled.json' in saved)==(mode=='frozen')
p=plan('fanin-control-20k-100','enp23s0','enp21s0')
streams={s:dict(unique=100,missing=0,duplicates=0,reordered=0,invalid_sequence=0,wrong_source=0,malformed_frames=0) for s in ('enp23s0','enp25s0')}
assert conservation(p,streams,[0,100,100],[0,0,0],{'enp23s0':2,'enp25s0':1})['status'].startswith('PASS_')
loss=copy.deepcopy(streams);loss['enp23s0'].update(unique=99,missing=1)
try:conservation(p,loss,[0,100,100],[1,0,0],{'enp23s0':2,'enp25s0':1})
except ValueError:pass
else:raise AssertionError('Control loss was accepted')
print('PASS control unfrozen/frozen observations,3bad-state controls and unchanged strict lossless grade; no hardware')
