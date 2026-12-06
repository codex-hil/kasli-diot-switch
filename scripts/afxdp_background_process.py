"""Owned bounded observer child. Caller retains all device leases.
No CLI or hardware authorization; commands supplied by reviewed live adapter.
"""
import json,subprocess,time
from pathlib import Path
from afxdp_background_interval import observer_interval
class BackgroundProcess:
 def __init__(self,command,lease_fd,directory,*,ready_timeout_s=3,finish_timeout_s=35):
  if not 0<ready_timeout_s<=3 or not 0<finish_timeout_s<=35:raise ValueError('Bounded observer timeouts required')
  self.command=list(command);self.lease=lease_fd;self.directory=Path(directory);self.ready_timeout=ready_timeout_s;self.finish_timeout=finish_timeout_s;self.process=None;self.log=None
  self.ready=self.directory/'background-ready.json';self.output=self.directory/'background.json'
 def start(self):
  if self.process is not None or self.ready.exists() or self.output.exists():raise ValueError('Fresh one-shot observer paths required')
  self.log=(self.directory/'background-child.log').open('x')
  try:
   self.process=subprocess.Popen(self.command,stdin=self.lease,stdout=self.log,stderr=subprocess.STDOUT,start_new_session=True)
   deadline=time.monotonic()+self.ready_timeout
   while True:
    if self.process.poll() is not None:raise RuntimeError('Observer exited before READY')
    if self.ready.exists():
     try:r=json.loads(self.ready.read_text())
     except json.JSONDecodeError:r={}
     stamp=r.get('ready_monotonic_ns')
     if type(stamp) is int and 0<=stamp<=time.monotonic_ns():return stamp
    if time.monotonic()>=deadline:raise TimeoutError('Observer READY timeout')
    time.sleep(.01)
  except BaseException:self.cancel();raise
 def finish(self,start_ns,end_ns):
  if self.process is None:raise RuntimeError('Observer not started')
  try:
   rc=self.process.wait(timeout=self.finish_timeout)
   if rc!=0:raise ValueError('Observer exited unsuccessfully')
   report=observer_interval(json.loads(self.output.read_text()),start_ns,end_ns)
   (self.directory/'background-interval-review.json').write_text(json.dumps(report,indent=2)+'\n')
   return report
  finally:self.cancel()
 def cancel(self):
  try:
   if self.process is not None and self.process.poll() is None:
    self.process.terminate()
    try:self.process.wait(timeout=2)
    except subprocess.TimeoutExpired:self.process.kill();self.process.wait(timeout=2)
   return self.process is None or self.process.poll() is not None
  finally:
   if self.log is not None:self.log.close();self.log=None
