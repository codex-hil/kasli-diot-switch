"""Explicit single-source EKF backend; no CLI or automatic hardware admission.
Outer harness must own local EKF+DIOT leases and canonical remote lease, verify
retained FPGA identity, fresh source proof and frozen deployment before use.
"""
import fcntl,hashlib,json,os,socket,sys
from pathlib import Path
from afxdp_fanin_live import LiveBackend,source_proof
from kd09_owned_process import OwnedProcess
from kd09_single_transcript import Transcript
from kd09_sustained_contract import plan,NATIVE_SHA
from kd09_generator_evidence import normalize
from afxdp_trial_checks import nic_delta
from plan_ekf_quiesce import NICS
class SingleBackend(LiveBackend):
 def __init__(self,p,probe,directory,lease_fd,proof):
  if p!=plan('kd09-single-1s-20k'):raise ValueError('First physical profile only;5s requires separate reviewed deployment')
  super().__init__(p,probe,directory,lease_fd,{p['source']:Path(proof)},uart_version=9)
  self.native_lines=[]
 def assert_lease(self):
  if os.geteuid()!=0 or socket.gethostname()!='CODEX-HIL-STATION1' or os.readlink('/proc/self/fd/'+str(self.lease))!='/home/codex-hil/.cache/kasli-diot-usb1-1.lock':raise ValueError('Root/exact host/canonical lease required')
  fcntl.flock(self.lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
  if self.native_sha256()!=NATIVE_SHA:raise ValueError('Immutable single native required')
  return True
 def native_sha256(self):return hashlib.sha256(self.probe.read_bytes()).hexdigest()
 def queue_proof(self,p):
  if p!=self.p:raise ValueError('Plan mismatch')
  q=source_proof(self.proofs[p['source']],p['source'],p['destination'],9)
  return dict(queue=q,ifindex=socket.if_nametoindex(p['destination']),source_bank=p['source_bank'])
 def _line(self,deadline):
  line=self.receiver.line(deadline);self.native_lines.append(line)
  (self.directory/'receiver-stdout.txt').write_text('\n'.join(self.native_lines)+'\n');return line
 def start_receiver(self,p,proof):
  if p!=self.p or not self.empty() or self.inspect()['ifindex']!=proof['ifindex']:raise ValueError('Plan/interface/existing owner mismatch')
  command=[str(self.probe),'--execute',p['destination'],str(proof['queue']),str(p['native_receive_ms']),str(p['count']),str(p['size']),NICS[p['source']][0]]
  self.save('receiver-command.json',command)
  self.receiver=OwnedProcess(command,self.lease)
  self.receiver.process=self.receiver.child
  t=Transcript(p,proof['ifindex']);self.receiver.transcript=t
  deadline=self.now()+4_000_000_000
  lines=[self._line(deadline) for _ in range(3)]
  for line in lines:t.feed(line)
  if t.state!='READY' or not self.attached(t.owned):raise ValueError('Native readiness ownership failed')
  return lines
 def owner(self):
  if self.receiver is None:return 0
  t=self.receiver.transcript
  return t.owned if self.attached(t.owned) else 0
 def generate(self,p,admission):
  if p!=self.p or not self.owner():raise ValueError('Owned closed profile required')
  path=self.directory/'generator.json';start=self.now()
  self.tool([sys.executable,str(self.base/'panel_pktgen_calibrate.py'),'--execute','--mode','single','--src',p['source'],'--dst',p['destination'],'--count',str(p['count']),'--size',str(p['size']),'--pps',str(p['requested_pps']),'--lock-fd','0','--output',str(path)],admission['generator_timeout_ns']/1e9)
  end=self.now();r=normalize(p,json.loads(path.read_text()),command_started_ns=start,command_ended_ns=end)
  self.save('generator-normalized.json',r);return r
 def wait_finished(self):
  return self._line(self.receiver.transcript.deadline+1_000_000_000)
 def write_private_ack(self,owned):
  if owned!=self.owner() or not self.receiver.transcript.deadline<=self.now()<=self.receiver.transcript.deadline+self.p['software_ack_guard_ns']:raise ValueError('ACK ownership/deadline failed')
  self.receiver.ack()
 def receive_results(self):
  deadline=self.now()+3_000_000_000;lines=[self._line(deadline) for _ in range(2)]
  try:self._line(deadline)
  except EOFError:pass
  else:raise ValueError('Unexpected trailing native output')
  code=self.receiver.child.wait(timeout=max(.001,(deadline-self.now())/1e9))
  if self.receiver.buffer:raise ValueError('Trailing partial native output')
  self.save('receiver-stderr.json',dict(text=self.receiver.errors.decode('utf8','replace'),returncode=code))
  if self.nic_before is None or self.nic_after is None:raise ValueError('Attached NIC evidence absent')
  self.save('nic-delta.json',nic_delta(self.nic_before,self.nic_after));return lines,code
 def cleanup_owned(self):
  gone=self.receiver is None or self.receiver.close()
  return gone and self.empty() and not Path('/proc/net/pktgen').exists()
 def cancel_owned(self):
  # No guessed detach: own child only; residual/foreign XDP retains leases.
  return self.cleanup_owned()
