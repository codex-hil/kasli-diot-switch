"""Owned UART subprocess with private readiness and monotonic capture deadline."""
import json,os,select,signal,subprocess,time
from pathlib import Path
class OwnedHistoryCapture:
 def __init__(self,command,lease_fd,log_path,duration_s=10,ready_timeout_s=2):
  self.process=None;self.log=None;self.ready=None;self.read_fd=None
  start=time.monotonic_ns();r,w=os.pipe();self.read_fd=r
  try:
   self.log=Path(log_path).open('xb')
   self.process=subprocess.Popen([*command,'--ready-fd',str(w)],stdin=lease_fd,stdout=self.log,stderr=subprocess.STDOUT,pass_fds=(w,),start_new_session=True)
  except BaseException:
   os.close(w);os.close(r);self.read_fd=None
   if self.log:self.log.close()
   raise
  os.close(w)
  try:
   deadline=time.monotonic()+ready_timeout_s;data=b''
   while b'\n' not in data:
    remaining=deadline-time.monotonic()
    if remaining<=0:raise TimeoutError('UART readiness timeout')
    if not select.select([r],[],[],remaining)[0]:raise TimeoutError('UART readiness timeout')
    chunk=os.read(r,1024)
    if not chunk:raise RuntimeError('UART exited before readiness')
    data+=chunk
    if len(data)>1024:raise ValueError('Oversized readiness')
   ready=json.loads(data.decode());now=time.monotonic_ns()
   if ready.get('status')!='UART_CAPTURE_READY' or ready.get('pid')!=self.process.pid or type(ready.get('started_ns')) is not int or type(ready.get('end_ns')) is not int:raise ValueError('Invalid UART readiness')
   if not start<=ready['started_ns']<=now or ready['end_ns']-ready['started_ns']!=int(duration_s*1e9) or self.process.poll() is not None:raise ValueError('Stale UART readiness/deadline')
   self.ready=ready
  except BaseException:
   if not self.cancel():raise RuntimeError('UART capture cleanup unknown')
   raise
  finally:
   os.close(r);self.read_fd=None
 def wait(self):
  if self.ready is None:raise RuntimeError('No UART readiness')
  try:rc=self.process.wait(timeout=max(0,(self.ready['end_ns']-time.monotonic_ns())/1e9)+2)
  except BaseException:
   if not self.cancel():raise RuntimeError('UART capture cleanup unknown')
   raise
  if self.log and not self.log.closed:self.log.close()
  if rc:raise RuntimeError('UART capture failed: '+str(rc))
 def cancel(self):
  try:
   if self.process is not None and self.process.poll() is None:
    os.killpg(self.process.pid,signal.SIGTERM)
    try:self.process.wait(timeout=2)
    except subprocess.TimeoutExpired:
     os.killpg(self.process.pid,signal.SIGKILL);self.process.wait(timeout=2)
   return self.process is None or self.process.poll() is not None
  except BaseException:return False
  finally:
   if self.log and not self.log.closed:self.log.close()
