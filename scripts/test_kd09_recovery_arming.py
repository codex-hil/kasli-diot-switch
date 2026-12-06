#!/usr/bin/env python3
"""Mock shared arm/calibrate/generate order and unchanged capture end/deadlines."""
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from kd09_attached_recovery_backend import AttachedRecoveryBackend
from kd09_attached_probe import frame,SOURCES
from afxdp_fanin_contract import plan
from afxdp_fanin_live import LiveBackend
for mode in ('success','reserve','calibration_failure','generator_failure'):
 with tempfile.TemporaryDirectory() as t:
  events=[];clock=[30_000_000_000];b=AttachedRecoveryBackend.__new__(AttachedRecoveryBackend)
  b.uart_version=9;b.p=plan('fanin-overload-100','enp23s0','enp21s0');b.receiver=SimpleNamespace(transcript=SimpleNamespace(owned=17,deadline=40_600_000_000));b.directory=Path(t);b.base=Path(t);b.lease=0;b.now=lambda:clock[0];b.attached=lambda n:n==17;b.rx_spacing_before=b'baseline';b.recovery_baseline_observed_ns=clock[0];saved={};b.save=lambda n,v:saved.__setitem__(n,v)
  class Capture:
   def __init__(self,*a,**kw):events.append('arm');self.ready={'started_ns':30_000_000_000,'end_ns':40_400_000_000 if mode=='reserve' else 40_000_000_000};self.cancelled=False
   def cancel(self):self.cancelled=True;return True
  def probe(*args):
   assert events==['arm'];events.append('calibration')
   if mode=='calibration_failure':raise ValueError('Probe failed')
   clock[0]+=200_000_000
   return dict(status='PASS_TWO_ATTACHED_L2_PROBES',phase='calibration',owned=17,started_ns=30_000_000_000,ended_ns=clock[0],cases=[dict(source=s,destination='enp21s0',size_without_fcs=60,sent_hex=frame(s,bytes(16),i).hex(),received_hex=[frame(s,bytes(16),i).hex()]) for i,s in enumerate(SOURCES)])
  def generate(p):
   events.append('generate');assert events==['arm','calibration','generate']
   if mode=='generator_failure':raise ValueError('Generator failed')
   return {'mock':True}
  with patch('kd08_parallel_trace_backend.OwnedHistoryCapture',Capture),patch('kd09_attached_recovery_backend.probe',side_effect=probe),patch.object(LiveBackend,'generate',side_effect=generate):
   try:b.after_baseline(owned=17,native_deadline_ns=40_600_000_000,baseline_raw=b'baseline');b.generate(b.p)
   except ValueError:assert mode!='success'
   else:
    assert mode=='success' and saved['history-schedule.json']['capture']['end_ns']==40_000_000_000 and saved['history-schedule.json']['generator_admission_ns']==30_200_000_000
   finally:assert b.cancel_observer()
  if mode=='reserve':assert events==['arm']
  if mode=='calibration_failure':assert 'generate' not in events
  assert b.history_capture.cancelled
print('PASS arm before calibration, actual GEN scheduling and3failure paths with unchanged capture end; no hardware')
