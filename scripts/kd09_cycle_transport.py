"""Owned three-child text/ACK transport. No NIC/BPF commands or live adapter."""
from kd09_owned_process import OwnedProcess
from kd09_single_transcript import Transcript
from kd09_sustained_contract import plan
from kd09_cycle_deadlines import NICS
class Transport:
 def __init__(self):self.children={};self.transcripts={};self.lines={};self.attempted=[];self.returncodes={}
 def start(self,dst,argv,lease_fd,ifindex,line_deadline_ns):
  if dst not in NICS or dst in self.attempted:raise ValueError('Unique dedicated receiver required')
  self.attempted.append(dst)
  child=OwnedProcess(argv,lease_fd);self.children[dst]=child;self.lines[dst]=[]
  t=Transcript(plan('kd09-single-800k-80k-10s',reviewed_1s=True),ifindex);self.transcripts[dst]=t
  for _ in range(3):t.feed(self.line(dst,line_deadline_ns))
  if t.state!='READY':raise ValueError('Native receiver not ready')
  return dict(owned=t.owned,deadline_ns=t.deadline)
 def line(self,dst,deadline):
  line=self.children[dst].line(deadline);self.lines[dst].append(line);return line
 def finished(self,dst):
  t=self.transcripts[dst];t.feed(self.line(dst,t.deadline+1_000_000_000))
  if t.state!='FINISHED':raise ValueError('Native finish missing')
 def ack(self,dst,owner,now_ns):
  self.transcripts[dst].ack(observed_owner=owner,now_ns=now_ns);self.children[dst].ack()
 def result(self,dst,deadline_ns):
  t=self.transcripts[dst];c=self.children[dst]
  for _ in range(2):t.feed(self.line(dst,deadline_ns))
  try:self.line(dst,deadline_ns)
  except EOFError:pass
  else:raise ValueError('Unexpected trailing native output')
  rc=c.child.wait(timeout=1);self.returncodes[dst]=rc
  if c.buffer or c.errors:raise ValueError('Trailing native output/stderr')
  return t.finish(rc)
 def cancel_attempt(self,dst):
  if dst not in self.attempted:raise ValueError('Foreign destination cancellation')
  c=self.children.get(dst)
  return c is None or c.close()
