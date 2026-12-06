#!/usr/bin/env python3
import json
from pathlib import Path
from functools import reduce
from operator import xor
from decode_panel_tx_reject import StreamDecoder as Decoder6
from decode_panel_progress import decode,StreamDecoder
p=Path(__file__).resolve().parents[1]/'evidence/panel3-kd06-smoke-v1-2026-10-24/results/candidate-ready-window1.json'
j=json.loads(p.read_text());raw=bytes.fromhex(j['raw_hex']);dec=Decoder6();assert dec.feed(raw)==j['packets']
at=raw.find(b'KD\x06');base=raw[at:at+399]
b=bytearray(b'KD\x07'+base[3:22]);b+=b''.join(v.to_bytes(4,'little') for v in (100,101,102));b+=base[22:398]
for _ in range(3):b+=b''.join(v.to_bytes(8,'little') for v in (1000,200,20,2,10,1,1,50))
b.append(reduce(xor,b,0));assert len(b)==603
r=decode(bytes(b));assert r['valid'] and [p['generation'] for p in r['tx_progress']]==[100,101,102]
assert r['tx_overflow']==j['packets'][0]['tx_overflow'] and r['banks']==j['packets'][0]['banks']
for mode in ('reserved','source','error','valid_error','blocked','episodes','longest','inactive','checksum','version','length'):
 bad=bytearray(b)
 if mode=='reserved':bad[5]|=64
 elif mode=='source':bad[5]=2|(6<<3)
 elif mode=='error':bad[5]=5|(1<<3)
 elif mode=='valid_error':bad[5]=128|2|(1<<3)
 elif mode in ('blocked','episodes','longest','inactive'):
  field={'blocked':2,'episodes':3,'longest':4,'inactive':7}[mode]
  bad[410+8*field:418+8*field]=(10000).to_bytes(8,'little')
 elif mode=='checksum':bad[33]^=1
 elif mode=='version':bad[2]=6
 elif mode=='length':bad.pop()
 if mode not in ('checksum','length'):bad[-1]=reduce(xor,bad[:-1],0)
 try:decode(bytes(bad))
 except ValueError:pass
 else:raise AssertionError(mode)
for source in (1,2,3,4,5):
 bad=bytearray(b);bad[5]=2|(source<<3);bad[-1]=reduce(xor,bad[:-1],0);r=decode(bad)
 assert not r['valid'] and r['error_source']==source and r['tx_overflow'] is None and all(p['counters'] is None for p in r['tx_progress'])
d=StreamDecoder();bad=bytearray(b);bad[66]^=1;stream=b'noise'+bytes(bad)+bytes(b)*2;rows=[]
for offset in range(0,len(stream),7):rows+=d.feed(stream[offset:offset+7])
assert len(rows)==2 and d.bad_packets>=1 and len(d.buffer)<=2
print('PASS KD07 decoder: real KD06 field preservation, 11 rejection controls, five error-source invalid suppression, chunked resynchronization')
