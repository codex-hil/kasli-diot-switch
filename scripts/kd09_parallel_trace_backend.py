"""Explicit KD09 control backend; inherits unchanged native deadlines/ownership.

No CLI or automatic hardware admission; a leased outer harness must supply
fresh source proofs, plan, pinned binary and verified image.
"""
from afxdp_fanin_live import LiveBackend,raw_window
from kd08_parallel_trace_backend import ParallelTraceControlBackend
from decode_panel_rx_spacing import decode
from assemble_panel_rx_spacing_trace import from_capture
from kd09_fanin_provider import diagnostics_delta

class RxSpacingControlBackend(ParallelTraceControlBackend):
 required_uart_version=9
 history_filename='history-attached-kd09.json'
 def capture_packet(self,label):
  if self.uart_version!=9:raise ValueError('Explicit KD09 control required')
  raw=LiveBackend.capture_packet(self,label)
  if label=='baseline':
   r=decode(raw)
   if r['trace']['port']!=0 or r['trace']['valid'] or r['trace']['error']!=5 or r['tx_first_fault_raw'][0]:raise ValueError('Fresh unfrozen trace0 baseline required')
   self.rx_spacing_before=raw
  return raw
 def record_history_capture(self,capture):
  if self.uart_version!=9 or self.p['profile']!=self.allowed_profile:raise ValueError('Closed explicit KD09 history profile required')
  frames=raw_window(capture,9);records=[decode(frame) for frame in frames]
  if self.require_history or any(r['trace']['valid'] for r in records):
   history=from_capture(capture)
   if history['port']!=0:raise ValueError('Expected trace port0')
   if self.require_history and (not history['rows'] or not history['rows'][-1]['event']&4):raise ValueError('Required first-reject terminal event absent')
   self.save('history-assembled.json',history)
   observation=dict(status='COMPLETE_FROZEN_HISTORY_CAPTURED',rows=len(history['rows']),session=history['session'])
  else:
   if any(r['trace']['port']!=0 or r['trace']['error']!=5 or r['tx_first_fault_raw'][0] for r in records):raise ValueError('Unexplained unfrozen trace state')
   observation=dict(status='NO_FROZEN_HISTORY_DURING_CAPTURE',scope='Not a lossless verdict; native/source/counter conservation still mandatory')
  self.save('history-observation.json',observation)
  if not hasattr(self,'rx_spacing_before'):raise ValueError('Attached pre-generator RX baseline absent')
  delta=diagnostics_delta(self.rx_spacing_before,frames[-1])
  self.save('rx-spacing-observation.json',dict(status='CLEAN_LOCAL_RX_COUNTER_WINDOW' if delta['rx_spacing_window_clean'] else 'RX_MEASUREMENT_NOT_QUALIFIED',diagnostics=delta,scope='Independent diagnostic; zero new pairs is possible; never permits loss or proves physical wire timing'))

class RxSpacingPressureBackend(RxSpacingControlBackend):
 """Closed 2x100/80k pressure: complete frozen first-reject history mandatory."""
 allowed_profile='fanin-overload-100'
 require_history=True
