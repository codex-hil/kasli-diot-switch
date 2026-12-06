#!/usr/bin/env python3
import json
from pathlib import Path
from functools import reduce
from operator import xor
from kd07_fanin_provider import snapshot,window,diagnostics_delta
from decode_panel_progress import StreamDecoder
root=Path(__file__).resolve().parents[1];p=root/'evidence/panel3-kd07-smoke-v1-2026-10-24/results'
def endpoint(label):
 ready=json.loads((p/(label+'.json')).read_text());cap=json.loads((p/Path(ready['windows'][-1]['capture']).name).read_text());raw=bytes.fromhex(cap['raw_hex']);dec=StreamDecoder();assert dec.feed(raw)==cap['packets']
 frames=[];offset=0
 while True:
  at=raw.find(b'KD\x07',offset)
  if at<0 or len(raw)-at<603:break
  frames.append(raw[at:at+603]);offset=at+603
 assert len(window(frames))>=2
 bad=bytearray(frames[-1]);bad[50:58]=(int.from_bytes(bad[50:58],'little')+1).to_bytes(8,'little');bad[-1]=reduce(xor,bad[:-1],0)
 try:window(frames[:-1]+[bytes(bad)])
 except ValueError:pass
 else:raise AssertionError('RX error changed inside KD07 provider window')
 return frames[-1]
a,b=endpoint('candidate-ready'),endpoint('final-ready');j=diagnostics_delta(a,b)
assert j['version']==7 and len(j['tx_progress'])==3
for row,blocked in zip(j['tx_progress'],(8,9,10)):
 assert row['before']['longest_blocked_run']==row['after']['longest_blocked_run']==1 and not row['max_history_increased']
 assert 'longest_blocked_run' not in row['counter_deltas'] and row['counter_deltas']['blocked_valid_cycles']==blocked
for mode in ('mutable','version','checksum','stalegen','counterreset','cpu','link','sequence'):
 bad=bytearray(b)
 if mode=='mutable':packet=bad
 else:
  if mode=='version':bad[2]=6
  elif mode=='checksum':bad[33]^=1
  elif mode=='stalegen':bad[22:26]=a[22:26]
  elif mode=='counterreset':bad[410:418]=(0).to_bytes(8,'little')
  elif mode=='cpu':bad[274:282]=(1).to_bytes(8,'little') # CPU overflow requires matching cause, or decode rejects.
  elif mode=='link':bad[4]=6
  elif mode=='sequence':bad[3]=a[3]
  if mode!='checksum':bad[-1]=reduce(xor,bad[:-1],0)
  packet=bytes(bad)
 try:diagnostics_delta(a,packet)
 except ValueError:pass
 else:raise AssertionError(mode)
print('PASS KD07 raw provider: two physical windows, absolute maximum1 retained with zero increase, blocked8/9/10, eight fail-closed controls')
