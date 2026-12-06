"""Strict offline adapter for unchanged pinned single-source native stdout.
ACK observations must come from the live owner query; text alone proves no ownership.
"""
import json,re
from kd09_sustained_contract import integer,plan
class Transcript:
 def __init__(self,p,ifindex):
  if p!=plan(p.get('profile'),reviewed_1s=True) or integer(ifindex)==0:raise ValueError('Closed plan/interface required')
  self.p=p;self.ifindex=ifindex;self.state='NEW'
 def feed(self,line):
  if not isinstance(line,str) or len(line)>8192:raise ValueError('Invalid line')
  line=line.rstrip('\r\n')
  if self.state=='NEW':
   m=re.fullmatch(r'OWNERSHIP_CANDIDATE ([1-9][0-9]*) ([1-9][0-9]*)',line)
   if not m or int(m[2])!=self.ifindex or int(m[1])>0xffffffff:raise ValueError('Wrong owner/interface')
   self.owned=int(m[1]);self.state='OWNED';return
  if self.state=='OWNED':
   m=re.fullmatch(r'RX_DEADLINE_NS ([1-9][0-9]*)',line)
   if not m or int(m[1])>=2**64:raise ValueError('Missing deadline')
   self.deadline=int(m[1]);self.state='DEADLINE';return
  if self.state=='DEADLINE' and line=='READY_ZERO_COPY':self.state='READY';return
  if self.state=='READY' and line=='RX_FINISHED_ATTACHED':self.state='FINISHED';return
  if self.state not in ('ACKED','SEQUENCE'):raise ValueError('Result/notice outside protocol')
  def pairs(items):
   d={}
   for k,v in items:
    if k in d:raise ValueError('Duplicate JSON key')
    d[k]=v
   return d
  try:r=json.loads(line,object_pairs_hook=pairs)
  except (TypeError,json.JSONDecodeError) as e:raise ValueError('Invalid JSON') from e
  if not isinstance(r,dict):raise ValueError('Object required')
  if self.state=='ACKED':
   keys=('expected','unique','missing','duplicates','reordered','invalid_sequence','foreign','wrong_source','malformed_frames')
   for k in keys:integer(r.get(k))
   if r.get('sequence_status')!='PASS_SEQUENCES' or r['expected']!=self.p['count'] or r['unique']!=self.p['count'] or any(r[k] for k in ('missing','duplicates','reordered','invalid_sequence','wrong_source','malformed_frames')) or r['foreign']>16:raise ValueError('Sequence integrity/count/background failed')
   self.sequence=r;self.state='SEQUENCE';return
  for k in ('packets','bytes','malformed','rx_dropped','rx_invalid_descs','rx_ring_full'):integer(r.get(k))
  if r.get('status')!='PASS_RX_PROBE' or r.get('stage')!='pre_detach_snapshot' or any(r.get(k) is not True for k in ('zero_copy','statistics_valid','cleanup_ok')) or any(r[k] for k in ('malformed','rx_dropped','rx_invalid_descs','rx_ring_full')):raise ValueError('Native/kernel/cleanup failed')
  if r['packets']!=self.sequence['unique']+self.sequence['foreign'] or r['bytes']<self.p['count']*self.p['size']:raise ValueError('Packet/byte accounting failed')
  self.final=r;self.state='DONE'
 def ack(self,*,observed_owner,now_ns):
  integer(now_ns);integer(observed_owner)
  if self.state!='FINISHED' or observed_owner!=self.owned or not self.deadline<=now_ns<=self.deadline+self.p['software_ack_guard_ns']:raise ValueError('ACK owner/state/deadline failed')
  self.ack_ns=now_ns;self.state='ACKED'
 def finish(self,returncode):
  if type(returncode) is not int or returncode!=0 or self.state!='DONE':raise ValueError('Crash/incomplete native output')
  return {k:self.sequence[k] for k in ('expected','unique','missing','duplicates','reordered','invalid_sequence','wrong_source','malformed_frames')}
