#!/usr/bin/env python3
import json,tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from kd08_trace_pressure_backend import TracePressureBackend
from afxdp_fanin_live import LiveBackend
from decode_panel_trace import StreamDecoder
root=Path(__file__).resolve().parents[1]
# Composite fixture: clean recorded counter body plus simulated frozen trace.
from functools import reduce
from operator import xor
trace=bytes(int(x) for x in (root/'evidence/kd08-mixed-2026-10-25/uart_bytes.txt').read_text().split())[:2118]
cap=json.loads((root/'evidence/panel3-kd08-smoke-v2-2026-10-25/results/final-ready-window0.json').read_text())
clean=bytes.fromhex(cap['raw_hex']);offset=0;wire=b''
for i in range(2):
 at=clean.find(b'KD\x08',offset);assert at>=0
 body=clean[at:at+602]+trace[1059*i+602:1059*i+1058]
 wire+=body+bytes([reduce(xor,body,0)]);offset=at+1059
capture=dict(version=8,status='VALID_COUNTER_PACKETS',raw_hex=wire.hex(),packets=StreamDecoder().feed(wire))
for mode in ('success','reserve','ownership','partial','wrongport','baseline_frozen'):
 with tempfile.TemporaryDirectory() as d:
  b=TracePressureBackend.__new__(TracePressureBackend);b.uart_version=8;b.p={'profile':'fanin-overload-100'};b.directory=Path(d);b.base=root/'scripts';b.lease=0
  calls=[];b.receiver=SimpleNamespace(transcript=SimpleNamespace(owned=17,deadline=50_000_000_000),until=lambda *a:calls.append(a));b.now=lambda:41_000_000_000 if mode=='reserve' else 30_000_000_000
  b.attached=lambda owned:mode!='ownership';b.save=lambda name,obj:(Path(d)/name).write_text(json.dumps(obj))
  def tool(args,timeout):
   assert timeout==12 and args[args.index('--duration')+1]=='10'
   c=json.loads(json.dumps(capture))
   if mode=='partial':c['raw_hex']=wire[:1059].hex();c['packets']=c['packets'][:1]
   if mode=='wrongport':
    raw=bytearray(wire)
    for at in (0,1059):raw[at+602]=1;raw[at+1058]^=1
    c['raw_hex']=raw.hex();c['packets']=StreamDecoder().feed(raw)
   Path(args[args.index('--output')+1]).write_text(json.dumps(c));return ''
  b.tool=tool
  try:
   if mode=='baseline_frozen':
    with patch.object(LiveBackend,'capture_packet',return_value=wire[:1059]):b.capture_packet('baseline')
   else:r=b.wait_finished()
  except ValueError:assert mode!='success',mode
  else:
   assert mode=='success' and r=={'owned':17} and calls
   assert len(json.loads((Path(d)/'history-assembled.json').read_text())['rows'])==11
print('PASS KD08 attached-history scheduling with composite clean-counter/mixed11rowfixture: success+5negativecontrols; no hardware')
