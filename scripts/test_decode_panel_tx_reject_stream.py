#!/usr/bin/env python3
from functools import reduce
from operator import xor
from decode_panel_tx_reject import decode,StreamDecoder

def packet(flags=128):
    b=bytearray(b'KD\x06\x2a\x07'+bytes([flags]))
    b+=b'\x01\x00\x00\x00'*4
    b+=bytes(216)
    for v in (0,1,2,(1<<64)-1):b+=v.to_bytes(8,'little')
    for v in (0,1,2,(1<<64)-1):b+=v.to_bytes(8,'little')+bytes(16)
    b+=bytes(32)
    b.append(reduce(xor,b,0));assert len(b)==399
    return bytes(b)
raw=packet();r=decode(raw)
assert r['tx_overflow']==[0,1,2,(1<<64)-1] and r['tx_generation']==1
for step in (1,2,3,17,398,399,1000):
    d=StreamDecoder();out=[];stream=b'noiseKD\x05'+raw+raw
    for i in range(0,len(stream),step):out+=d.feed(stream[i:i+step])
    assert len(out)==2 and all(x['sequence']==42 for x in out)
    assert len(d.buffer)<=2
bad=bytearray(raw);bad[40]^=1
d=StreamDecoder();out=d.feed(bytes(bad)+raw)
assert len(out)==1 and d.bad_packets>0
for flags in (0x20,0x40,0x81,0x88,0x18,0x05,0x10):
    try:decode(packet(flags))
    except ValueError:pass
    else:raise AssertionError(('invalid flags admitted',flags))
for flags in (0x09,0x12):
    r=decode(packet(flags));assert not r['valid'] and r['tx_overflow'] is None
    assert all(b['counters'] is None for b in r['banks'])
print('PASS KD06 stream boundaries/noise/legacy exclusion, checksum resync, flag validation, CPU64-bit counter and invalid suppression')
