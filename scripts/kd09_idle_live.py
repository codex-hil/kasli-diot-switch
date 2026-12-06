"""Closed no-generator EKF lifecycle backend. No CLI/automatic HW admission.
Outer harness retains all station/board leases and verifies frozen artifacts.
"""
import json,os,re,signal,subprocess,sys,time
from types import SimpleNamespace
from kd09_single_live import SingleBackend
from kd09_sustained_contract import plan
from kd09_owned_process import OwnedProcess
class IdleBackend(SingleBackend):
 def __init__(self,probe,directory,lease_fd):
  super().__init__(plan('kd09-single-1s-20k'),probe,directory,lease_fd,'/no-source-proof-used-by-idle-diagnostic')
  self.directory.chmod(0o700);self.observer=None;self.observer_log=None;self.finished=False
 def save(self,name,value=None):
  if isinstance(name,dict) and value is None:return super().save('idle-lifecycle.json',name)
  return super().save(name,value)
 def preflight(self):
  self.assert_lease();self.assert_static()
 def start_observer(self):
  ready=self.directory/'observer-ready.json';out=self.directory/'passive.json'
  if ready.exists() or out.exists():raise FileExistsError('Observer artifacts exist')
  self.observer_log=(self.directory/'observer.log').open('w')
  self.observer=subprocess.Popen([sys.executable,str(self.base/'kd09_passive_headers.py'),'--execute','--output',str(out),'--ready-notice',str(ready)],stdin=self.lease,stdout=self.observer_log,stderr=subprocess.STDOUT,start_new_session=True)
  deadline=self.now()+2_000_000_000
  while self.now()<deadline:
   if self.observer.poll() is not None:raise RuntimeError('Observer exited before readiness')
   if ready.exists():
    if ready.is_symlink() or ready.stat().st_uid!=os.geteuid():raise ValueError('Foreign readiness file')
    try:r=json.loads(ready.read_text())
    except json.JSONDecodeError:time.sleep(.01);continue
    if r.get('interfaces')!=['enp21s0','enp23s0','enp25s0'] or type(r.get('ready_ns')) is not int or not deadline-2_000_000_000<=r['ready_ns']<=self.now() or type(r.get('end_ns')) is not int or not 12_000_000_000<r['end_ns']-r['ready_ns']<=20_000_000_000:raise ValueError('Bad observer readiness')
    self.observer_end=r['end_ns'];return r
   time.sleep(.01)
  raise TimeoutError('Observer readiness deadline')
 def start_idle_native(self):
  if not self.empty():raise ValueError('Existing XDP owner')
  index=self.inspect()['ifindex'];command=[str(self.probe),'--execute','enp21s0','1','1000']
  self.save('idle-native-command.json',command);self.receiver=OwnedProcess(command,self.lease);self.receiver.process=self.receiver.child
  deadline=self.now()+4_000_000_000;lines=[self._line(deadline) for _ in range(3)]
  owner=re.fullmatch(r'OWNERSHIP_CANDIDATE ([1-9][0-9]*) ([1-9][0-9]*)',lines[0]);end=re.fullmatch(r'RX_DEADLINE_NS ([1-9][0-9]*)',lines[1])
  if not owner or not end or int(owner[2])!=index or not 0<int(owner[1])<=0xffffffff or lines[2]!='READY_ZERO_COPY':raise ValueError('Bad idle native readiness')
  self.receiver.transcript=SimpleNamespace(owned=int(owner[1]),ifindex=index,deadline=int(end[1]))
  return dict(owned=int(owner[1]),deadline_ns=int(end[1]))
 def wait_finished(self):
  line=self._line(self.receiver.transcript.deadline+1_000_000_000)
  if line!='RX_FINISHED_ATTACHED':raise ValueError('FINISHED notice required')
  self.finished=True
 def ack(self,owned):
  if not self.finished:raise ValueError('No FINISHED before ACK')
  return self.write_private_ack(owned)
 def native_result(self):
  deadline=self.now()+3_000_000_000;r=json.loads(self._line(deadline))
  try:self._line(deadline)
  except EOFError:pass
  else:raise ValueError('Unexpected extra native result')
  rc=self.receiver.child.wait(timeout=max(.001,(deadline-self.now())/1e9))
  if rc or self.receiver.buffer or r.get('stage')!='pre_detach_snapshot' or any(type(r.get(k)) is not int or r[k]<0 for k in ('packets','bytes')):raise ValueError('Idle native exit/trailing/accounting failed')
  self.save('idle-native-result.json',r);return r
 def native_empty(self):return self.cleanup_owned()
 def cancel_native(self):return self.cleanup_owned()
 def finish_observer(self):
  rc=self.observer.wait(timeout=max(.001,(self.observer_end-self.now())/1e9+2))
  if rc:raise ValueError('Observer failed')
  return json.loads((self.directory/'passive.json').read_text())
 def cancel_observer(self):
  try:
   if self.observer is not None and self.observer.poll() is None:
    os.killpg(self.observer.pid,signal.SIGTERM)
    try:self.observer.wait(timeout=1)
    except subprocess.TimeoutExpired:os.killpg(self.observer.pid,signal.SIGKILL);self.observer.wait(timeout=1)
   return self.observer is None or self.observer.poll() is not None
  finally:
   if self.observer_log is not None:self.observer_log.close()
 def postcheck(self):self.assert_static()
 def generate(self,*a,**kw):raise ValueError('Generator forbidden in idle diagnostic')
