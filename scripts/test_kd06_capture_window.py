#!/usr/bin/env python3
from copy import deepcopy
from functools import reduce
from operator import xor
from pathlib import Path
from decode_panel_tx_reject import decode,StreamDecoder
from panel_counter_window import validate

def record(seq,gen,count=0):
 b=bytearray(b'KD\x06'+bytes([seq,7,128]));b+=gen.to_bytes(4,'little')*4
 for _ in range(3):b+=(10).to_bytes(8,'little')+bytes(64)
 b+=count.to_bytes(8,'little')+bytes(24)
 b+=count.to_bytes(8,'little')+bytes(88)+bytes(32)
 b.append(reduce(xor,b,0));assert len(b)==399
 return bytes(b)
a=decode(record(255,0xffffffff));b=decode(record(0,0,2));assert validate([a,b],6)
for mode in ('missing','bool','negative','large','cause','decrease','reserved','decoded','unpublished','txgen','version','sequence','error'):
 x,y=deepcopy(a),deepcopy(b)
 if mode=='missing':del y['tx_reject_counters']
 elif mode=='bool':y['tx_reject_counters'][0]['data_only']=True
 elif mode=='negative':y['tx_reject_counters'][0]['data_only']=-1
 elif mode=='large':y['tx_reject_counters'][0]['data_only']=2**64
 elif mode=='cause':y['tx_reject_counters'][0]['both']=1
 elif mode=='decrease':x['tx_reject_counters'][0]['data_only']=3;x['tx_overflow'][0]=3
 elif mode=='reserved':y['tx_first_fault_raw'][0]=(1<<63)|(1<<53)
 elif mode=='decoded':y['tx_first_fault'][0]={}
 elif mode=='unpublished':y['tx_first_fault_raw'][0]=1
 elif mode=='txgen':y['tx_generation']=x['tx_generation']
 elif mode=='version':y['version']=5
 elif mode=='sequence':y['sequence']=4
 elif mode=='error':y['error']=1
 assert not validate([x,y],6),mode
# Real mixed-language UART bytes contain valid/timeout/recovery packets.
root=Path(__file__).resolve().parents[1]
raw=bytes(map(int,(root/'evidence/kd06-pipeline-mixed-2026-10-24/uart_bytes.txt').read_text().split()))
d=StreamDecoder();packets=[]
for i in range(0,len(raw),7):packets+=d.feed(raw[i:i+7])
assert len(packets)==3 and not d.bad_packets and not packets[1]['valid']
first,last=deepcopy(packets[0]),deepcopy(packets[2]);last['sequence']=(first['sequence']+1)&255
assert validate([first,last],6) and not validate(packets,6)
# Local FIFO reset may clear metadata independently of lifetime totals.
for k in ('tx_first_fault_raw','tx_first_fault'):last[k]=[0]*4 if k.endswith('raw') else [None]*4
assert validate([first,last],6)
print('PASS KD06 windows: wrap, 13 negative controls, real mixed UART replay, timeout rejection, local FIFO reset')
