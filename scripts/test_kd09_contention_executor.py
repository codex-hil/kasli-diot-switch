"""Synthetic coupled component checks, no privileged backend or hardware."""
import unittest
from copy import deepcopy
from kd09_contention_executor import execute
from kd09_contention_contract import SOURCES,FIELDS
from kd09_contention_generator import PROFILE
from afxdp_fanin_executor import CleanupUnknown

class Backend:
 def __init__(self,fault=None):self.time=1000000000;self.fault=fault;self.acks=[];self.started=False;self.cleaned=False;self.saved=None;self.owner_id=42
 def now(self):return self.time
 def cancelled(self):return self.fault=='cancel' and self.started
 def preflight(self,p):
  if self.fault=='preflight':raise ValueError('preflight')
 def start(self,p):
  self.started=True
  if self.fault=='partial':raise ValueError('partial start')
  return dict(owned=42,deadline_ns=21000000000)
 def baseline(self):return b'baseline'
 def validate_baseline(self,x):return self.fault!='baseline'
 def owner(self):
  if self.fault=='slow-owner' and self.time>=21000000000:self.time+=200000000
  return 43 if self.fault=='foreign' else self.owner_id
 def generate(self,p,end):
  start=self.time;self.time+=1500000000
  if self.fault=='generator-late':self.time=end+1
  text='started: 1000000us stopped: 2250000us\nerrors: 0\nResult: OK: 1250000(c1000000+d250000) usec, 100000 (1514byte,0frags)'
  return dict(status='CALIBRATION_CAPTURED_NOT_FORWARDING_SIGNOFF',cleanup='owned pktgen module unloaded',profile=PROFILE,mode='fanin',pairs=[[s,'enp21s0'] for s in SOURCES],count=100000,size_without_fcs=1514,requested_pps=80000,generator_cpu_assignment=[dict(source=s,cpu=i) for i,s in enumerate(SOURCES)],generator_results={'/proc/net/pktgen/'+s+'@kasli':text for s in SOURCES})
 def wait_finished(self,end):
  self.time=end+(200000000 if self.fault=='finished-late' else 0)
  return dict(owned=42,deadline_ns=end,finished_attached=self.fault!='not-finished')
 def capture(self,label,end):
  self.time+=3000000000
  if self.fault==label+'-late':self.time=end+1
  return label.encode()
 def validate_pressure(self,a,z):
  return dict(rx_delta=[0,100000,100000],tx_delta=[0 if self.fault=='no-pressure' else 90000,0,0],link_reset_clean=True)
 def probe_recovery(self,end):
  self.time+=500000000
  if self.fault=='probe-late':self.time=end+1
  rows=[]
  for s,mac in zip(SOURCES,('00c08801f642','00c08801f644')):
   f='00c08801f640'+mac+'88b5'+'00'*46
   rows.append(dict(source=s,sent_hex=f,received_hex=[f]))
  return rows
 def validate_recovery(self,a,z,r):return self.fault!='recovery-invalid'
 def ack(self,owner,deadline_ns):self.acks.append(owner);self.owner_id=0
 def results(self):
  row=dict.fromkeys(FIELDS,0);row.update(expected=100000,unique=55000,missing=45000)
  if self.fault=='native-error':row['duplicates']=1
  return {s:deepcopy(row) for s in SOURCES}
 def cancel_owned(self):self.cleaned=True;return self.fault!='cleanup'
 def verify_cleanup(self):return self.fault!='cleanup-check'
 def save(self,r):
  if self.fault=='save':raise OSError('disk full')
  self.saved=deepcopy(r)

class Lifecycle(unittest.TestCase):
 def test_positive(self):
  b=Backend();r=execute(b)
  self.assertEqual(r['status'],'PASS_OFFLINE_CONTENTION_LIFECYCLE_NOT_HW_SIGNOFF')
  self.assertEqual(b.acks,[42]);self.assertTrue(b.cleaned);self.assertFalse(r['retain_leases'])
 def test_fail_before_ack(self):
  for f in ('preflight','partial','baseline','foreign','cancel','generator-late','finished-late','slow-owner','not-finished','pressure-late','no-pressure','probe-late','recovery-late','recovery-invalid'):
   with self.subTest(fault=f):
    b=Backend(f);r=execute(b);self.assertEqual(b.acks,[]);self.assertEqual(r['status'],'FAIL_CONTENTION')
    self.assertEqual(b.cleaned,b.started)
 def test_native_error_after_ack(self):
  b=Backend('native-error');r=execute(b);self.assertEqual(b.acks,[42]);self.assertEqual(r['status'],'FAIL_CONTENTION')
 def test_unknown_cleanup(self):
  for f in ('cleanup','cleanup-check'):
   r=execute(Backend(f));self.assertTrue(r['retain_leases']);self.assertEqual(r['status'],'FAIL_CONTENTION_CLEANUP_UNKNOWN')
 def test_failed_save_retains(self):
  with self.assertRaises(CleanupUnknown):execute(Backend('save'))
if __name__=='__main__':unittest.main()
