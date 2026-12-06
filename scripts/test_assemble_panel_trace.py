#!/usr/bin/env python3
import json
from functools import reduce
from operator import xor
from pathlib import Path
from assemble_panel_trace import assemble,from_capture
from decode_panel_trace import StreamDecoder
from test_decode_fifo_trace import words
root=Path(__file__).resolve().parents[1]
raw=bytes(int(x) for x in (root/'evidence/kd08-mixed-2026-10-25/uart_bytes.txt').read_text().split())
real=assemble([raw[:1059],raw[1059:2118]]);assert len(real['rows'])==11
wire=raw[:2118];capture=dict(version=8,status='VALID_COUNTER_PACKETS',raw_hex=wire.hex(),packets=StreamDecoder().feed(wire));assert from_capture(capture)==real

def packet(chunk,serial):
 p=bytearray(raw[:602]);p[3]=serial%256
 for k in range(7):p[6+4*k:10+4*k]=(serial+1).to_bytes(4,'little')
 first=8*chunk;p+=bytes([0,128,first,8,64,0 if first==56 else first+8,0,0])
 for index in range(first,first+8):
  rank=(index-7)%64
  row=words(index,rank+1,4 if rank==63 else 1,count=64,cursor=7,wrapped=1);row[4]=rank
  p+=b''.join(w.to_bytes(4,'little') for w in row)
 p.append(reduce(xor,p,0));return bytes(p)
packets=[packet(k,k) for k in range(8)]
result=assemble(packets);assert len(result['rows'])==64 and result['rows'][0]['index']==7 and result['rows'][-1]['index']==6
repeated=assemble(packets+[packet(0,8)]);assert repeated['duplicate_rows']==8

def edit(p,fn):
 p=bytearray(p);fn(p);p[-1]=reduce(xor,p[:-1],0);return bytes(p)
negative={
 'partial':packets[:-1],
 'sequence_gap':[packets[0],edit(packets[1],lambda p:p.__setitem__(3,5)),*packets[2:]],
 'session_change':[packets[0],edit(packets[1],lambda p:p.__setitem__(610+45,2)),*packets[2:]],
 'trace_error_after_partial':[packets[0],edit(packets[1],lambda p:p.__setitem__(603,5)),*packets[2:]],
 'conflicting_repeat':packets+[edit(packet(0,8),lambda p:p.__setitem__(610+8,p[610+8]^1))],
 'counter_invalid':[edit(packets[0],lambda p:p.__setitem__(5,0)),*packets[1:]],
 'no_frozen_history':[raw[2118:3177],raw[2118:3177]],
}
for name,data in negative.items():
 try:assemble(data)
 except ValueError:pass
 else:raise AssertionError('Accepted '+name)
print(json.dumps(dict(status='PASS_OFFLINE_TRACE_ASSEMBLY',actual_mixed_rows=11,synthetic_wrapped_rows=64,consistent_duplicate_rows=8,negative_controls=len(negative),scope='Actual mixed simulation wire and synthetic wrapped fixture; not hardware history'),indent=2))
