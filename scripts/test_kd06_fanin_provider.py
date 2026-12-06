#!/usr/bin/env python3
from functools import reduce
from operator import xor
from pathlib import Path
from copy import deepcopy
from kd06_fanin_provider import snapshot,window,diagnostics_delta

def packet(seq=0,gen=1,total=0,causes=None,fault=0,cpu=0):
 b=bytearray(b'KD\x06'+bytes([seq,7,128]));b+=gen.to_bytes(4,'little')*4
 for _ in range(3):b+=(10+seq).to_bytes(8,'little')+bytes(64)
 b+=total.to_bytes(8,'little')+bytes(16)+cpu.to_bytes(8,'little')
 for v in ((causes or (total,0,0))+ (0,)*9):b+=v.to_bytes(8,'little')
 b+=fault.to_bytes(8,'little')+bytes(24);b.append(reduce(xor,b,0));return bytes(b)
def reject(fn):
 try:fn()
 except ValueError:return
 raise AssertionError('Invalid evidence admitted')
a=packet();b=packet(seq=1,gen=2,total=2)
assert window([a,b])[-1]['version']==6
j=diagnostics_delta(a,b);assert j['ports'][0]['causes']['data_only']==2
fault=(1<<63)|(1<<49)|(1<<51)|(1<<16)
c=packet(seq=2,gen=3,total=3,fault=fault)
assert diagnostics_delta(b,c)['ports'][0]['metadata_epoch']=='newly_observed'
d=packet(seq=3,gen=4,total=4,fault=fault)
assert diagnostics_delta(c,d)['ports'][0]['metadata_epoch']=='preexisting'
e=packet(seq=4,gen=5,total=4)
assert diagnostics_delta(d,e)['ports'][0]['metadata_epoch']=='cleared_or_replaced'
for bad in (bytearray(a),b'KD\x05'+a[3:],packet(total=2,causes=(1,0,0)),packet(cpu=1),packet(fault=1)):
 reject(lambda bad=bad:snapshot(bad))
for pair in ([a,a],[b,a],[a,packet(seq=2,gen=2)],[packet(total=2,causes=(0,2,0)),packet(seq=1,gen=2,total=3)]):reject(lambda pair=pair:window(pair))
# Real physical KD06 finite-smoke UART windows; strict byte replay.
from decode_panel_tx_reject import StreamDecoder
import json
root=Path(__file__).resolve().parents[1];p=root/'evidence/panel3-kd06-smoke-v1-2026-10-24/results'
for label in ('candidate-ready-window1','final-ready-window0'):
 capture=json.loads((p/(label+'.json')).read_text());raw=bytes.fromhex(capture['raw_hex']);dec=StreamDecoder();assert dec.feed(raw)==capture['packets'] and not dec.bad_packets
 frames=[];offset=0
 while True:
  at=raw.find(b'KD\x06',offset)
  if at<0 or len(raw)-at<399:break
  frames.append(raw[at:at+399]);offset=at+399
 assert len(window(frames))>=2
print('PASS KD06 provider: causes, metadata epochs, nine rejection controls, two physical UART window replays')
