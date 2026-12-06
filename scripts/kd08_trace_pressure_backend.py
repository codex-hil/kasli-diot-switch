"""Explicit KD08 history capture inside existing native receive deadline."""
import json,sys
from decode_panel_trace import decode
from assemble_panel_trace import from_capture
from afxdp_fanin_live import LiveBackend,raw_window

class TracePressureBackend(LiveBackend):
 allowed_profile="fanin-overload-100"
 require_history=True
 def capture_packet(self,label):
  if self.uart_version!=8:raise ValueError('Trace pressure requires explicit KD08')
  raw=super().capture_packet(label)
  if label=='baseline':
   r=decode(raw)
   if r['trace']['valid'] or r['trace']['error']!=5 or r['tx_first_fault_raw'][0]:raise ValueError('Source trace must be unfrozen before traffic')
  return raw
 def wait_finished(self):
  if self.uart_version!=8 or self.p['profile']!=self.allowed_profile:raise ValueError('Closed KD08 overload profile required')
  owned=self.receiver.transcript.owned
  if not self.attached(owned) or self.receiver.transcript.deadline-self.now()<12_000_000_000:raise ValueError('Insufficient attached history capture reserve')
  path=self.directory/'history-attached-kd08.json'
  self.tool([sys.executable,str(self.base/'capture_panel_counters.py'),'--lock-fd','0','--duration','10','--version','8','--output',str(path)],12)
  if not self.attached(owned):raise ValueError('Ownership lost during history capture')
  self.record_history_capture(json.loads(path.read_text()))
  return super().wait_finished()

 def record_history_capture(self,capture):
  frames=raw_window(capture,8)
  records=[decode(frame) for frame in frames]
  if self.require_history or any(r['trace']['valid'] for r in records):
   history=from_capture(capture)
   if history['port']!=0:raise ValueError('Expected destination trace port0')
   self.save('history-assembled.json',history)
   self.save('history-observation.json',dict(status='COMPLETE_FROZEN_HISTORY_CAPTURED',rows=len(history['rows']),session=history['session']))
  else:
   if any(r['trace']['port']!=0 or r['trace']['error']!=5 or r['tx_first_fault_raw'][0] for r in records):raise ValueError('No-history state is not a verified unfrozen source')
   self.save('history-observation.json',dict(status='NO_FROZEN_HISTORY_DURING_CAPTURE',scope='Not a lossless verdict; ordinary final counters/native conservation must still pass'))

class TraceControlBackend(TracePressureBackend):
 allowed_profile="fanin-control-20k-100"
 require_history=False
