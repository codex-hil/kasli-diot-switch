#!/usr/bin/env python3
import copy,json,tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from kd09_parallel_trace_backend import RxSpacingPressureBackend
from kd09_test_model import capture
from afxdp_fanin_live import raw_window
from afxdp_fanin_live import LiveBackend
from afxdp_fanin_contract import plan
root=Path(__file__).resolve().parents[1]
wire=bytes(map(int,(root/'evidence/kd09-mixed-v1-2026-10-25/uart_bytes.txt').read_text().split()))
fixture=capture(2,3,110,trace_parts=[wire[602:1058],wire[1371+602:1371+1058]])
for mode in ('success','reserve','ownership','generator_failure','capture_failure','partial'):
 with tempfile.TemporaryDirectory() as d:
  clock=[30_000_000_000];calls=[];saved={};owned=[0]
  b=RxSpacingPressureBackend.__new__(RxSpacingPressureBackend);b.uart_version=9;b.rx_spacing_before=raw_window(capture(0,1,10),9)[-1];b.p=plan('fanin-overload-100','enp23s0','enp21s0');b.directory=Path(d);b.base=root/'scripts';b.lease=0;b.now=lambda:clock[0]
  def attached(n):owned[0]+=1;return not(mode=='ownership' and owned[0]>1)
  b.attached=attached;b.save=lambda name,obj:saved.__setitem__(name,obj)
  def until(*args):clock[0]=40_600_000_000
  b.receiver=SimpleNamespace(transcript=SimpleNamespace(owned=17,deadline=40_600_000_000),until=until)
  class Capture:
   def __init__(self,*args,**kwargs):self.ready=dict(status='UART_CAPTURE_READY',pid=999,started_ns=30_000_000_000,end_ns=40_400_000_000 if mode=='reserve' else 40_000_000_000);self.cancelled=False
   def wait(self):
    if mode=='capture_failure':raise RuntimeError('Injected capture failure')
    c=copy.deepcopy(fixture)
    if mode=='partial':c['packets']=c['packets'][:1];c['raw_hex']=''
    (b.directory/'history-attached-kd09.json').write_text(json.dumps(c));clock[0]=40_000_000_000
   def cancel(self):self.cancelled=True;return True
  def generate(p):
   calls.append('generate');assert b.history_capture.ready;clock[0]+=1_000_000_000
   if mode=='generator_failure':raise RuntimeError('Injected generator failure')
   return {'generated':True}
  with patch('kd08_parallel_trace_backend.OwnedHistoryCapture',Capture),patch.object(LiveBackend,'generate',side_effect=generate):
   try:
    b.generate(b.p)
    # Old sequential12s guard would fail at9.6s; concurrent capture stillfits.
    if mode=='success':assert b.receiver.transcript.deadline-b.now()==9_600_000_000
    result=b.wait_finished()
   except (ValueError,RuntimeError):assert mode!='success'
   else:
    assert mode=='success' and result=={'owned':17}
    assert saved['history-observation.json']['status']=='COMPLETE_FROZEN_HISTORY_CAPTURED'
    assert saved['rx-spacing-observation.json']['status']=='RX_MEASUREMENT_NOT_QUALIFIED'
   finally:assert b.cancel_observer()
  if mode in ('reserve','ownership'):assert not calls,'Generator ran without admission'
  assert b.history_capture.cancelled
  # Even if UART cancellation cannot be confirmed, still clean native ownership.
  b.history_capture.cancel=lambda:False
  with patch.object(LiveBackend,'cancel_owned',return_value=True) as native:assert b.cancel_owned() is False;native.assert_called_once()
print('PASS KD09 pressure parallel UART scheduling with9.6s post-GEN reserve,5negativepaths, no generator before admission, independent native cleanup; no hardware')
