#!/usr/bin/env python3
"""Synthetic complete executor dispatch: RX diagnostics never excuse losses."""
from functools import reduce
from operator import xor
from test_kd07_executor_diagnostic_retention import KD07,BANKS
from afxdp_fanin_contract import plan
from afxdp_fanin_executor import execute
from rx_spacing_window import U64
class KD09(KD07):
 uart_version=9
 def __init__(self,dirty=False,loss=False,unstable=False,invalid=False):
  super().__init__();self.dirty=dirty;self.loss=loss;self.unstable=unstable;self.invalid=invalid
 def capture_packet(self,label):
  b=bytearray(super().capture_packet(label)[:-1]);b[2]=9
  if not self.loss:b[250:258]=bytes(8);b[282:290]=bytes(8)
  if label=='final' and self.unstable:b[450:458]=(1).to_bytes(8,'little')
  g=int.from_bytes(b[6:10],'little')
  b+=bytes([0,5,0,0,0,0,0,0])+bytes(448)
  for p in range(3):
   n=100 if label=='final' and p in (1,2) else 0
   words=(n,n,0,0,0,0,0,0,n if self.dirty else 0,U64,0,0)
   if self.invalid and label=='preflight':b+=bytes([4])+bytes(103)
   else:b+=bytes([128,0,0,0])+g.to_bytes(4,'little')+b''.join(v.to_bytes(8,'little') for v in words)
  b.append(reduce(xor,b,0));return bytes(b)
 def receive_results(self):
  rows=super().receive_results()
  if not self.loss:
   for row in rows.values():row.update(unique=100,missing=0)
  return rows
p=plan('fanin-control-20k-100','enp23s0','enp21s0')
for dirty in (False,True):
 for loss in (False,True):
  b=KD09(dirty,loss)
  try:r=execute(p,b,BANKS)
  except ValueError as e:assert loss and 'lossless' in str(e),e
  else:assert not loss and r['status'].startswith('PASS_')
  assert b.acked and 'cleanup' in b.calls
  assert b.saved['kd09-diagnostics-delta.json']['rx_spacing_window_clean']==(not dirty)
for unstable,invalid in ((True,False),(False,True)):
 b=KD09(unstable=unstable,invalid=invalid)
 try:execute(p,b,BANKS)
 except ValueError as e:
  assert ('TX link/restart/inactivity' if unstable else 'Invalid KD09 RX bank') in str(e),e
 else:raise AssertionError('Invalid trial accepted')
 if invalid:assert 'start' not in b.calls
 else:assert b.acked and 'cleanup' in b.calls and 'kd09-diagnostics-delta.json' in b.saved
print('PASS KD09 full synthetic executor: clean/dirty RX x lossless/lossy, link transient, invalid preflight; no hardware')
