"""Offline multi-RX protocol model. No process/device calls or implicit ACK."""
from afxdp_traffic_admission import NICS

class Barrier:
 def __init__(self,pairs):
  self.pairs=tuple(pairs)
  if len(self.pairs) not in (2,3) or any(len(p)!=2 or p[0] not in NICS or p[1] not in NICS or p[0]==p[1] for p in self.pairs):raise ValueError('Dedicated duplex/cycle only')
  if len({p[0] for p in self.pairs})!=len(self.pairs) or len({p[1] for p in self.pairs})!=len(self.pairs) or {p[0] for p in self.pairs}!={p[1] for p in self.pairs}:raise ValueError('Unique closed source/destination set required')
  self.state='READY';self.ready={};self.ends={};self.finished={};self.acks=set();self.clean=set();self.last_ns=-1;self.events=[]
 def fail(self,reason):
  self.state='ABORT';self.events.append(('ABORT',reason));return False
 def time(self,now):
  if type(now) is not int or now<0 or now<self.last_ns:self.fail('Clock regression');raise ValueError('Monotonic integer time required')
  self.last_ns=now
 def receiver_ready(self,dst,deadline,now):
  self.time(now)
  if self.state!='READY' or dst not in {p[1] for p in self.pairs} or dst in self.ready or type(deadline) is not int or deadline-now<4_000_000_000:return self.fail('Invalid/duplicate/late readiness')
  self.ready[dst]=now;self.ends[dst]=deadline;self.events.append(('READY',dst));return True
 def baseline_complete(self,now,alive,valid):
  self.time(now)
  if self.state!='READY' or set(self.ready)!={p[1] for p in self.pairs} or alive is not True or valid is not True or min(self.ends.values())-now<4_000_000_000:return self.fail('Shared baseline admission failed')
  self.state='GENERATING';self.events.append(('BASELINE_ALL_ATTACHED',now));return True
 def generator_complete(self,now,valid):
  self.time(now)
  if self.state!='GENERATING' or valid is not True:return self.fail('Generator group failed')
  self.state='DRAIN';self.events.append(('GENERATOR_COMPLETE',now));return True
 def receiver_finished(self,dst,now):
  self.time(now)
  if self.state!='DRAIN' or dst not in self.ready or dst in self.finished:return self.fail('Invalid/duplicate/early finish')
  self.finished[dst]=now;self.events.append(('FINISHED_ATTACHED',dst));return True
 def final_complete(self,now,alive,valid):
  self.time(now)
  if self.state!='DRAIN' or set(self.finished)!=set(self.ready) or alive is not True or valid is not True or now-min(self.finished.values())>=10_000_000_000:return self.fail('Final snapshot missing/late/invalid')
  self.state='ACK';self.events.append(('FINAL_ALL_ATTACHED',now));return True
 def ack(self,dst,now):
  self.time(now)
  if self.state!='ACK' or dst not in self.ready or dst in self.acks or now-min(self.finished.values())>=10_000_000_000:return self.fail('Invalid/duplicate/late ACK')
  self.acks.add(dst);self.events.append(('ACK',dst))
  if self.acks==set(self.ready):self.state='CLEANUP'
  return True
 def cleaned(self,dst,valid):
  if dst not in {p[1] for p in self.pairs} or dst in self.clean or valid is not True:return self.fail('Cleanup unconfirmed')
  self.clean.add(dst)
  if self.clean=={p[1] for p in self.pairs} and self.state=='CLEANUP':self.state='PASS_PROTOCOL_MODEL'
  return True
