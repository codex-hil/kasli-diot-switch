"""Explicit KD07 fan-in adapter with bounded passive background observation.
Requires the same inherited local/remote board leases as LiveBackend; no CLI.
"""
import sys
from afxdp_fanin_live import LiveBackend
from afxdp_background_process import BackgroundProcess
class ObservedLiveBackend(LiveBackend):
 def __init__(self,*args,**kwargs):
  if kwargs.get('uart_version')!=7:raise ValueError('Observed adapter requires explicit KD07')
  super().__init__(*args,**kwargs);self.observer=None;self.interval_start=None;self.interval_end=None
 def start_receiver(self,p,queues):
  self.assert_lease()
  ready=self.directory/'background-ready.json';output=self.directory/'background.json'
  command=[sys.executable,str(self.base/'capture_afxdp_background.py'),'--execute','--lock-fd','0','--duration','30','--background-event-limit','4096','--ready-file',str(ready),'--output',str(output)]
  self.observer=BackgroundProcess(command,self.lease,self.directory);self.observer.start()
  return super().start_receiver(p,queues)
 def capture_packet(self,label):
  if label in ('baseline','final'):
   if self.observer is None or self.observer.process.poll() is not None:raise ValueError('Observer not alive over acquisition')
   if label=='baseline':self.interval_start=self.now()
  result=super().capture_packet(label)
  if label=='final':self.interval_end=self.now()
  return result
 def finish_observer(self):
  if self.observer is None:raise ValueError('Observer absent')
  return self.observer.finish(self.interval_start,self.interval_end)
 def cancel_observer(self):return self.observer is None or self.observer.cancel()
