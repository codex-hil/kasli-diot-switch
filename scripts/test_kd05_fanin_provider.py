#!/usr/bin/env python3
from functools import reduce
from operator import xor
from kd05_fanin_provider import snapshot,window

def packet(seq=0,gen=1,frames=10,tx=0,cpu=0,flags=128,link=7,fault=0):
    b=bytearray(b'KD\x05'+bytes([seq,link,flags]));b+=gen.to_bytes(4,'little')*4
    for p in range(3):b+=frames.to_bytes(8,'little')+bytes(56)+fault.to_bytes(8,'little')
    for v in (0,tx,0,cpu):b+=v.to_bytes(8,'little')
    b.append(reduce(xor,b,0));return bytes(b)
a=packet(seq=255,gen=0xffffffff);b=packet(seq=0,gen=0,frames=110,tx=3)
rows=window([a,b]);assert rows[1]['rx']['frames']==[110]*3 and rows[1]['tx_overflow']['values']==[0,3,0]
for bad in (packet(cpu=1),packet(link=3),packet(flags=0x12),packet(fault=(1<<63)),b'KD\x04'+a[3:],bytearray(a)):
    try:snapshot(bad)
    except ValueError:pass
    else:raise AssertionError('Unqualified snapshot admitted')
for pair in ([a,a],[a,packet(seq=1,gen=0)],[b,packet(seq=1,gen=1,frames=100)],[packet(tx=9),packet(seq=1,gen=2,tx=8)]):
    try:window(pair)
    except ValueError:pass
    else:raise AssertionError('Stale/gapped/reset window admitted')
print('PASS KD05 raw provider: RX/TX normalization, sequence/generation wrap, CPU/link/fault/invalid/version/type admission, stale/gap/RX reset/TX reset rejection')
