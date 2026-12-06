#!/usr/bin/env python3
"""Optional hook order and native cancellation/deadline guards; synthetic backend."""
from test_afxdp_fanin_executor import Fake,P,BANKS
from afxdp_fanin_executor import execute
class Hooks(Fake):
 def after_baseline(self,*,owned,native_deadline_ns,baseline_raw):
  assert owned==42 and native_deadline_ns==20_000_000_000 and self.calls[-1]=='baseline' and isinstance(baseline_raw,bytes)
  self.calls.append('calibration')
  if self.fault=='calibration':raise ValueError('Missing kernel-delivery proof')
 def before_ack(self,*,owned,native_deadline_ns,pressure_before_raw,pressure_after_raw):
  assert owned==42 and native_deadline_ns==20_000_000_000 and self.calls[-1]=='final'
  assert isinstance(pressure_before_raw,bytes) and isinstance(pressure_after_raw,bytes)
  self.calls.append('recovery')
  if self.fault=='recovery':raise ValueError('Missing recovery proof')
  if self.fault=='late_recovery':self.t=30_000_000_000
 def write_private_ack(self,owner,token):
  assert owner==42 and token==b'A' and self.calls[-1]=='recovery';self.calls.append('ack');self.acked=True
for fault in (None,'calibration','recovery','late_recovery'):
 b=Hooks(fault)
 try:r=execute(P,b,BANKS)
 except ValueError:
  assert fault is not None and b.cancelled and not b.acked
  if fault=='calibration':assert 'generate' not in b.calls
 else:assert fault is None and r['status'].startswith('PASS_') and b.acked and 'cleanup' in b.calls
print('PASS optional calibration/pre-ACK hooks and3failure paths; unchanged legacy sequence and late-ACK rejection; no hardware')
