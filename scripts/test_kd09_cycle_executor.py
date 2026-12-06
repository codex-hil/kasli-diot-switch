import unittest
from afxdp_sustained_plan import SUSTAINED_PAIRS
import test_kd09_cycle_accounting as fixture
from kd09_cycle_executor import execute
class Model:
 def __init__(self,fault=None):self.fault=fault;self.t=1;self.started=[];self.cleaned=[];self.acks=[];self.generated=0
 def preflight(self):
  if self.fault=='preflight':raise ValueError('foreign existing XDP')
 def cancelled(self):return self.fault=='cancel' and len(self.started)==2
 def start(self,src,dst):
  self.started.append(dst)
  if self.fault=='partial' and len(self.started)==2:raise RuntimeError('partial child start')
  return dict(deadline_ns=35000000000,owned=40+len(self.started))
 def owners(self):return {d:(99 if self.fault=='foreign' and i==0 else 41+i) for i,(_,d) in enumerate(SUSTAINED_PAIRS)}
 def ack_owners(self,acknowledged):return self.owners()
 def baseline(self):pass
 def now(self):return self.t
 def generate(self,a):self.generated+=1;self.t=11000000001;return fixture.Accounting().record()
 def wait_finished(self,ends):self.t=35000000000
 def final_snapshot(self,budget):
  self.t=45000000000 if self.fault=='latefinal' else 40000000000;return {}
 def validate_attached(self,final):
  if self.fault=='raw':raise ValueError('CRC/NIC evidence rejected')
  return dict(rx_delta=[800000]*3,tx_delta=[0]*3,bank_map={s:i for i,(s,_) in enumerate(SUSTAINED_PAIRS)},link_reset_clean=True)
 def ack(self,dst,owner):self.acks.append(dst)
 def results(self):return {s:dict(expected=800000,unique=800000,missing=0,duplicates=0,reordered=0,invalid_sequence=0,wrong_source=0,malformed_frames=0) for s,_ in SUSTAINED_PAIRS}
 def cancel_attempt(self,dst):self.cleaned.append(dst);return self.fault!='cleanup'
 def verify_cleanup(self):return True
 def save(self,result):self.result=result
class Lifecycle(unittest.TestCase):
 def test_success(self):
  b=Model();r=execute(b);self.assertEqual(r['status'],'PASS_OFFLINE_CYCLE_LIFECYCLE_ACCOUNTING');self.assertEqual(r['accounting']['unique'],2400000);self.assertEqual(len(b.acks),3)
 def test_partial_cancel_and_foreign_no_generation(self):
  for f in ('preflight','partial','cancel','foreign'):
   b=Model(f);r=execute(b)
   with self.subTest(f=f):self.assertEqual(b.generated,0);self.assertFalse(r['status'].startswith('PASS'));self.assertEqual(b.cleaned,list(reversed(b.started)))
 def test_bad_final_no_ack(self):
  for f in ('latefinal','raw'):
   b=Model(f);r=execute(b)
   with self.subTest(f=f):self.assertFalse(b.acks);self.assertFalse(r['status'].startswith('PASS'))
 def test_unknown_child_retains(self):
  r=execute(Model('cleanup'));self.assertEqual(r['status'],'FAIL_CYCLE_CLEANUP_UNKNOWN');self.assertTrue(r['retain_leases'])
if __name__=='__main__':unittest.main()
