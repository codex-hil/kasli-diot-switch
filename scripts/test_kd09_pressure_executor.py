#!/usr/bin/env python3
"""Complete synthetic pressure executor must retain required history and accounting."""
from pathlib import Path
from test_kd09_executor_diagnostic_retention import KD09,BANKS
from kd09_parallel_trace_backend import RxSpacingPressureBackend
from kd09_test_model import capture
from afxdp_fanin_executor import execute
from afxdp_fanin_contract import plan
root=Path(__file__).resolve().parents[1]
wire=bytes(map(int,(root/'evidence/kd09-mixed-v1-2026-10-25/uart_bytes.txt').read_text().split()))
parts=[wire[602:1058],wire[1371+602:1371+1058]]
class Pressure(KD09):
 allowed_profile='fanin-overload-100';require_history=True
 def __init__(self,mode):super().__init__(loss=mode!='lossless');self.mode=mode;self.p=plan(self.allowed_profile,'enp23s0','enp21s0')
 def capture_packet(self,label):
  raw=super().capture_packet(label)
  if label=='baseline':self.rx_spacing_before=raw
  return raw
 def generate(self,p):
  result=super().generate(p);result['requested_pps']=80000;return result
 def wait_finished(self):
  pieces=[parts[0],parts[0]] if self.mode=='partial' else parts
  c=capture(3,3,110,trace_parts=None if self.mode=='absent' else pieces)
  RxSpacingPressureBackend.record_history_capture(self,c)
  return super().wait_finished()
for mode in ('complete','absent','partial','lossless'):
 b=Pressure(mode)
 try:r=execute(b.p,b,BANKS)
 except ValueError as e:
  assert mode!='complete',e
  if mode in ('absent','partial'):assert not b.acked and b.cancelled and 'final' not in b.calls
  else:assert b.acked and 'cleanup' in b.calls and 'Missing sequences' in str(e),e
 else:
  assert mode=='complete' and r['missing']==r['tx_overflow']==100
  assert b.saved['history-assembled.json']['rows'][-1]['event']&4 and b.acked and 'cleanup' in b.calls
print('PASS KD09 complete synthetic pressure executor: required history and overflow/missing conservation,3negative paths; no hardware')
