#!/usr/bin/env python3
"""Synthetic executor: failed lossless control must retain cause evidence."""
from functools import reduce
from operator import xor
from test_afxdp_fanin_executor import Fake,BANKS
from afxdp_fanin_contract import plan
from afxdp_fanin_executor import execute
class KD07(Fake):
 uart_version=7
 def __init__(self):super().__init__();self.saved={}
 def save(self,name,value):self.saved[name]=value
 def capture_packet(self,label):
  raw=super().capture_packet(label);b=bytearray(b'KD\x06'+raw[3:-1]);b+=(100 if label=='final' else 0).to_bytes(8,'little')+bytes(120);gen=int.from_bytes(raw[6:10],'little');b=bytearray(b'KD\x07'+b[3:22]+gen.to_bytes(4,'little')*3+b[22:]);b+=b''.join(v.to_bytes(8,'little') for v in (10000+gen*1000,10,1,1,1,0,0,0))*3;b.append(reduce(xor,b,0));return bytes(b)
 def generate(self,p):
  r=super().generate(p);r['requested_pps']=20000;return r
p=plan('fanin-control-20k-100','enp23s0','enp21s0');backend=KD07()
try:execute(p,backend,BANKS)
except ValueError as e:assert 'lossless' in str(e),e
else:raise AssertionError('Lossy control passed')
assert backend.acked and 'cleanup' in backend.calls
assert backend.saved['kd07-diagnostics-delta.json']['ports'][0]['causes']['data_only']==100
print('PASS lossy KD07 control fails after cleanup and retains cause evidence')
class Unstable(KD07):
 def capture_packet(self,label):
  b=bytearray(super().capture_packet(label))
  if label=='final':b[450:458]=(1).to_bytes(8,'little');b[-1]=reduce(xor,b[:-1],0)
  return bytes(b)
backend=Unstable()
try:execute(p,backend,BANKS)
except ValueError as e:assert 'TX link/restart/inactivity' in str(e),e
else:raise AssertionError('Transient link event was ignored')
assert backend.acked and 'cleanup' in backend.calls and backend.saved['kd07-diagnostics-delta.json']['tx_progress'][0]['counter_deltas']['link_down_edges']==1
print('PASS transient TX link event fails stable trial after cleanup; diagnostics retained')
