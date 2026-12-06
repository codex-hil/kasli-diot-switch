#!/usr/bin/env python3
"""Synthetic executor: failed lossless control must retain cause evidence."""
from functools import reduce
from operator import xor
from test_afxdp_fanin_executor import Fake,BANKS
from afxdp_fanin_contract import plan
from afxdp_fanin_executor import execute
class KD06(Fake):
 uart_version=6
 def __init__(self):super().__init__();self.saved={}
 def save(self,name,value):self.saved[name]=value
 def capture_packet(self,label):
  raw=super().capture_packet(label);b=bytearray(b'KD\x06'+raw[3:-1]);b+=(100 if label=='final' else 0).to_bytes(8,'little')+bytes(120);b.append(reduce(xor,b,0));return bytes(b)
 def generate(self,p):
  r=super().generate(p);r['requested_pps']=20000;return r
p=plan('fanin-control-20k-100','enp23s0','enp21s0');backend=KD06()
try:execute(p,backend,BANKS)
except ValueError as e:assert 'lossless' in str(e),e
else:raise AssertionError('Lossy control passed')
assert backend.acked and 'cleanup' in backend.calls
assert backend.saved['kd06-diagnostics-delta.json']['ports'][0]['causes']['data_only']==100
print('PASS lossy KD06 control fails after cleanup and retains cause evidence')
