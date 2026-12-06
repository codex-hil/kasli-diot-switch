"""Owned parallel UART collection before generation; fixed native/ACK windows."""
import json,sys
from kd08_trace_pressure_backend import TraceControlBackend
from afxdp_fanin_live import LiveBackend
from afxdp_fanin_executor import CleanupUnknown
from owned_history_capture import OwnedHistoryCapture

class ParallelTraceControlBackend(TraceControlBackend):
 required_uart_version=8
 history_filename='history-attached-kd08.json'
 def arm_history(self,p):
  if self.uart_version!=self.required_uart_version or p!=self.p or p['profile']!=self.allowed_profile:raise ValueError('Closed instrumented plan required')
  if getattr(self,'history_capture',None) is not None:raise ValueError('History capture already started')
  if not self.attached(self.receiver.transcript.owned):raise ValueError('Receiver not owned before UART start')
  path=self.directory/self.history_filename
  command=[sys.executable,str(self.base/'capture_panel_counters.py'),'--lock-fd','0','--duration','10','--version',str(self.required_uart_version),'--output',str(path)]
  self.history_capture=OwnedHistoryCapture(command,self.lease,self.directory/'history-capture.log',duration_s=10)
 def generate_armed(self,p):
  if self.uart_version!=self.required_uart_version or p!=self.p or p['profile']!=self.allowed_profile:raise ValueError('Closed instrumented plan required')
  if getattr(self,'history_capture',None) is None:raise ValueError('History must be armed before generation')
  owned=self.receiver.transcript.owned
  try:
   ready=self.history_capture.ready;deadline=self.receiver.transcript.deadline
   if not self.attached(owned):raise ValueError('Receiver ownership lost before generator')
   now=self.now()
   self.save('history-schedule.json',dict(capture=ready,native_deadline_ns=deadline,generator_admission_ns=now,receive_window_ms=p['receive_ms'],ack_window_s=p['ack_timeout_s']))
   if ready['end_ns']+300_000_000>deadline or now+int(p['generator_timeout_s']*1e9)>ready['end_ns']:raise ValueError('Insufficient parallel history reserve before generator')
   return super().generate(p)
  except BaseException:
   if not self.history_capture.cancel():raise CleanupUnknown('UART cancellation unknown before/after generation')
   raise
 def generate(self,p):
  self.arm_history(p)
  return self.generate_armed(p)
 def wait_finished(self):
  h=getattr(self,'history_capture',None)
  if h is None:raise ValueError('Parallel UART capture not started')
  owned=self.receiver.transcript.owned
  if not self.attached(owned):raise ValueError('Receiver ownership lost before UART result')
  h.wait()
  if not self.attached(owned):raise ValueError('Receiver ownership lost after UART result')
  self.record_history_capture(json.loads((self.directory/self.history_filename).read_text()))
  return LiveBackend.wait_finished(self)
 def cancel_observer(self):
  h=getattr(self,'history_capture',None)
  return True if h is None else h.cancel()
 def cancel_owned(self):
  history_ok=self.cancel_observer();native_ok=super().cancel_owned()
  return history_ok and native_ok
 def cleanup_owned(self):
  history_ok=self.cancel_observer();native_ok=super().cleanup_owned()
  return history_ok and native_ok
