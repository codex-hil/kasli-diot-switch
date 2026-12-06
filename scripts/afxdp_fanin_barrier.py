"""Pure fan-in sequencing gate. No hardware executor or automatic ACK I/O."""
from copy import deepcopy
from afxdp_fanin_contract import snapshot_check,conservation,validate_snapshot,validated_rx_delta
class FaninBarrier:
 def __init__(self,p):
  from afxdp_fanin_contract import plan
  if not isinstance(p,dict) or not isinstance(p.get('pairs'),list) or len(p['pairs'])!=2 or not all(isinstance(x,(tuple,list)) and len(x)==2 for x in p['pairs']):raise ValueError('Invalid plan shape')
  if p!=plan(p.get('profile'),p['pairs'][0][0],p.get('destination')):raise ValueError('Canonical closed plan required')
  self.plan=deepcopy(p);self.state='NEW';self.last=-1;self.before=None;self.after=None
 def fail(self,message):self.state='FAILED';raise ValueError(message)
 def tick(self,now):
  if type(now) is not int or now<0 or now<self.last:self.fail('Clock regression')
  self.last=now
 def need(self,state,now):
  self.tick(now)
  if self.state!=state:self.fail('Out-of-order fan-in action')
 def preflight(self,capabilities,now):
  self.need('NEW',now)
  if not isinstance(capabilities,dict):self.fail('Invalid capabilities')
  if capabilities.get('rx_lifetime64') is not True or capabilities.get('tx_overflow_lifetime64') is not True:self.fail('RX/TX lifetime telemetry unavailable; no receiver/generator admission')
  self.state='CAPABLE'
 def ready(self,owned,deadline,queues,now):
  self.need('CAPABLE',now)
  sources={s for s,_ in self.plan['pairs']}
  if type(owned) is not int or owned<=0 or type(deadline) is not int or deadline-now<7_000_000_000:self.fail('Ownership/deadline invalid')
  if not isinstance(queues,dict):self.fail('Invalid queue proof')
  if set(queues)!=sources or any(type(v) is not int or v not in (1,2) for v in queues.values()) or len(set(queues.values()))!=1:self.fail('Two source flows not proven on same supported RX queue')
  self.owned=owned;self.deadline=deadline;self.state='READY'
 def baseline(self,snapshot,attached,now):
  self.need('READY',now)
  if not attached or self.deadline-now<4_000_000_000:self.fail('Baseline receiver or generation margin invalid')
  try:validate_snapshot(snapshot)
  except ValueError as exc:self.fail(str(exc))
  self.before=deepcopy(snapshot);self.state='BASELINED'
 def generation_start(self,attached,now):
  self.need('BASELINED',now)
  if not attached or self.deadline-now<4_000_000_000:self.fail('Generator deadline/receiver invalid')
  self.generation_started=now;self.state='GENERATING'
 def generated(self,record,now):
  self.need('GENERATING',now)
  from afxdp_fanin_generator_check import check
  if now-self.generation_started>3_000_000_000 or self.deadline-now<1_000_000_000:self.fail('Whole generator command exceeded budget/drain margin')
  try:check(record,self.plan)
  except ValueError as exc:self.fail(str(exc))
  self.generation_finished=now;self.state='GENERATED'
 def finished(self,owned,attached,now):
  self.need('GENERATED',now)
  if owned!=self.owned or not attached or now<self.deadline or now-self.deadline>2_000_000_000 or now-self.generation_finished<1_000_000_000:self.fail('Native finish/drain/lifetime invalid')
  self.finished_at=now;self.state='FINISHED'
 def final(self,snapshot,attached,now):
  self.need('FINISHED',now)
  if not attached or now-self.finished_at>=9_000_000_000:self.fail('Final snapshot missed attached ACK window')
  try:
   self.tx_delta=snapshot_check(self.before,snapshot)
   self.rx_delta=validated_rx_delta(self.before,snapshot)
  except ValueError as exc:self.fail(str(exc))
  self.after=deepcopy(snapshot);self.state='FINAL_CAPTURED'
 def ack(self,owned,attached,now):
  self.need('FINAL_CAPTURED',now)
  if owned!=self.owned or not attached or now-self.finished_at>=9_000_000_000:self.fail('ACK owner/lifetime/deadline invalid')
  self.state='ACKED';return b'A'
 def grade(self,streams,rx_delta,source_banks,cleanup,now):
  self.need('ACKED',now)
  if cleanup is not True:self.fail('Cleanup unknown; caller must retain device leases')
  if rx_delta!=self.rx_delta:self.fail('Caller RX delta differs from captured snapshots')
  try:result=conservation(self.plan,streams,self.rx_delta,self.tx_delta,source_banks)
  except ValueError as exc:self.fail(str(exc))
  self.state='DONE';return result
