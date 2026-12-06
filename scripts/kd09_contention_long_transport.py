"""Actual owned-child/private ACK transport; no NIC/BPF commands or discovery.
Caller must validate command/native pin and retain shared leases before launch.
"""
import time
from kd09_owned_process import OwnedProcess
from kd09_contention_long_transcript import Transcript

class Transport:
 def __init__(self):
  self.child=None;self.attempted=False;self.lines=[];self.returncode=None;self.ack_ns=None;self.eof_observed=False
 def line(self,deadline):
  row=self.child.line(deadline);self.lines.append(row);return row
 def start(self,argv,lease_fd,line_deadline_ns):
  if self.attempted:raise ValueError('Only one receiver attempt per transport')
  self.attempted=True
  self.child=OwnedProcess(argv,lease_fd);self.transcript=Transcript()
  for _ in range(3):self.transcript.feed(self.line(line_deadline_ns))
  if self.transcript.state!='READY':raise ValueError('Native not READY')
  return dict(owned=self.transcript.owned,deadline_ns=self.transcript.deadline)
 def finished(self):
  t=self.transcript;t.feed(self.line(t.deadline+150000000))
  if t.state!='FINISHED':raise ValueError('Native FINISHED absent')
  return dict(owned=t.owned,deadline_ns=t.deadline,finished_attached=True)
 def ack(self,owner,deadline_ns):
  now=time.monotonic_ns()
  if now>deadline_ns or now>self.transcript.deadline+8700000000:
   raise ValueError('Private ACK outside original guard')
  self.transcript.ack(owner);self.child.ack();self.ack_ns=time.monotonic_ns()
  if self.ack_ns>deadline_ns:raise ValueError('ACK write exceeded deadline')
 def results(self):
  t=self.transcript;c=self.child;deadline=t.deadline+9000000000
  for _ in range(4):t.feed(self.line(deadline))
  try:self.line(deadline)
  except EOFError:self.eof_observed=True
  else:raise ValueError('Trailing native line')
  remaining=(deadline-time.monotonic_ns())/1e9
  if remaining<=0:raise TimeoutError('Native result deadline')
  self.returncode=c.child.wait(timeout=min(1,remaining))
  if c.buffer or c.errors:raise ValueError('Trailing native bytes or stderr')
  return t.finish(self.returncode)
 def cancel(self):
  return self.child is None or self.child.close()
