"""Explicit station/owned-process composition. No CLI or implicit admission.
Outer root runner must enforce host/canonical leases/frozen manifest and V2 fixture.
"""
import hashlib,json,sys
from pathlib import Path
from afxdp_fanin_live import LinkNotReady
from kd09_contention_long_contract import plan,SOURCES
from kd09_contention_proofs import validate as proofs_validate,recheck
from kd09_contention_long_transport import Transport
from kd09_contention_observation import interval,recovery,nics
from kd09_cycle_baseline_window import qualify
from kd09_contention_long_deadlines import generation
from kd09_attached_probe import probe
from ekf_quiesce_transaction import durable_write

NATIVE_SHA='0c967b8a936ed4f9b1cbe474cc1ca8d37f2f251ed8cfba12d08ddbe41960b3a0'
class Backend:
 def __init__(self,io,binary,proofs,directory):
  self.io=io;self.binary=Path(binary);self.proofs=proofs;self.directory=Path(directory)
  self.directory.mkdir(exist_ok=False);self.transport=Transport();self.ready=None;self.baseline_events=[];self.owner_checks=[]
 def now(self):return self.io.now()
 def cancelled(self):return self.io.cancelled()
 def save_file(self,name,value):
  durable_write(self.directory/name,value)
 def preflight(self,p):
  if p!=plan():raise ValueError('Closed plan required')
  self.io.assert_lease();self.io.policy()
  if hashlib.sha256(self.binary.read_bytes()).hexdigest()!=NATIVE_SHA:raise ValueError('Native candidate hash mismatch')
  for n in ('enp21s0','enp23s0','enp25s0'):
   r=self.io.inspect(n)
   if any(r[k] for k in ('prog_id','drv_prog_id','skb_prog_id','hw_prog_id')):raise ValueError('Preexisting XDP left untouched')
  self.proof_receipt=proofs_validate(self.proofs);self.save_file('source-proofs.json',self.proof_receipt)
 def start(self,p):
  self.io.assert_lease();recheck(self.proof_receipt)
  q=self.proof_receipt['sources']['enp23s0']['queue']
  argv=[str(self.binary),'--execute-contention-long-v1','enp21s0',str(q),'35000','800000','800000','1514','00:c0:88:01:f6:42','00:c0:88:01:f6:44']
  self.save_file('start-intent.json',dict(argv=argv,started_ns=self.now()))
  self.ready=self.transport.start(argv,self.io.lease,self.now()+2000000000)
  self.save_file('native-ready.json',self.ready);return self.ready
 def owner(self):
  self.io.assert_lease();r=self.io.inspect('enp21s0',100000000)
  if r['ifindex']!=5 or r['prog_id']!=r['drv_prog_id'] or r['skb_prog_id'] or r['hw_prog_id']:raise ValueError('Destination owner invalid')
  self.owner_checks.append(dict(started_ns=self.now(),inspection=r))
  return r['prog_id']
 def baseline(self):
  for attempt in range(4):
   # Reserve fullcapture + generation/drain before every observation, never retry traffic.
   generation(self.now()+3900000000,self.ready['deadline_ns'],owned=self.ready['owned'],observed_owner=self.owner(),attached=True,baseline_settled=True)
   data=self.io.capture_contention('baseline',self.now()+3900000000,self.ready['owned'])
   self.save_file(f'baseline-{attempt}.json',data)
   try:qualify(data['capture'])
   except LinkNotReady:
    self.baseline_events.append(dict(attempt=attempt,status='LINK_NOT_READY'));self.save_file('baseline-events.json',self.baseline_events);continue
   self.before=data;self.baseline_events.append(dict(attempt=attempt,status='STABLE'));self.save_file('baseline-events.json',self.baseline_events);return data
  raise ValueError('No complete stable baseline within bounded attempts')
 def validate_baseline(self,data):return qualify(data['capture'])['status']=='WHOLE_PRELOAD_KD09_WINDOW_STABLE'
 def generate(self,p,deadline):
  self.io.assert_lease();recheck(self.proof_receipt);self.io.policy()
  path=self.directory/'generator.json'
  self.io.tool([sys.executable,str(self.io.scripts/'panel_pktgen_calibrate.py'),'--execute','--profile',p['profile'],'--mode','fanin','--src','enp23s0','--dst','enp21s0','--count','800000','--size','1514','--pps','80000','--lock-fd','0','--output',str(path)],deadline-self.now())
  return json.loads(path.read_text())
 def wait_finished(self,deadline):
  self.io.assert_lease()
  if deadline!=self.ready['deadline_ns']:raise ValueError('Changed native deadline')
  return self.transport.finished()
 def capture(self,label,deadline):
  data=self.io.capture_contention(label,deadline,self.ready['owned']);self.save_file(label+'.json',data);return data
 def validate_pressure(self,a,z):
  nics(a['nic'],z['nic'],self.ready['owned']);return interval(a['capture'],z['capture'])
 def probe_recovery(self,deadline):
  self.io.assert_lease()
  if self.now()+750000000>deadline:raise ValueError('Full recovery probe budget unavailable')
  self.probe=probe(self.io.lease,self.ready['owned'],lambda owner:self.owner()==owner,'recovery')
  self.save_file('recovery-probes.json',self.probe)
  return [{k:r[k] for k in ('source','sent_hex','received_hex')} for r in self.probe['cases']]
 def validate_recovery(self,a,z,probes):
  if not a['ended_ns']<=self.probe['started_ns']<self.probe['ended_ns']<=z['started_ns']:raise ValueError('Recovery probe/capture ordering invalid')
  nics(a['nic'],z['nic'],self.ready['owned']);r=recovery(a['capture'],z['capture'])
  self.save_file('recovery-interval.json',r);return True
 def ack(self,owner,deadline):self.io.assert_lease();self.transport.ack(owner,deadline)
 def results(self):return self.transport.results()
 def cancel_owned(self):return self.transport.cancel()
 def verify_cleanup(self):return self.io.verify_cleanup()
 def save(self,result):
  self.save_file('native-transcript.json',dict(lines=self.transport.lines,returncode=self.transport.returncode,ack_ns=self.transport.ack_ns,eof_observed=getattr(self.transport,'eof_observed',False)))
  self.save_file('owner-checks.json',self.owner_checks)
  self.save_file('trial-result.json',result)
