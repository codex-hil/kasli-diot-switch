"""Long executor+V2 transaction, synthetic hardware callbacks."""
import tempfile,unittest
from pathlib import Path
import test_kd09_contention_executor as finite
import test_kd09_fixture_transaction_v2 as fixture
import test_kd09_contention_long_components as components
from kd09_contention_long_contract import SOURCES,FIELDS,PROFILE
from kd09_contention_long_executor import execute
from kd09_contention_long_transaction import execute as transaction
class Backend(finite.Backend):
 def start(self,p):
  r=super().start(p);r['deadline_ns']=36000000000;return r
 def generate(self,p,end):
  self.time+=10500000000
  if self.fault=='generator-late':self.time=end+1
  return components.record()
 def validate_pressure(self,a,z):
  return dict(rx_delta=[0,800000,800000],tx_delta=[0 if self.fault=='no-pressure' else 720000,0,0],link_reset_clean=True)
 def results(self):
  r=dict.fromkeys(FIELDS,0);r.update(expected=800000,unique=440000,missing=360000)
  if self.fault=='native-error':r['duplicates']=1
  return {s:dict(r) for s in SOURCES}
class Model(fixture.Model):
 def __init__(self,fault=None):super().__init__(fault);self.calls=0;self.child=None
 def quiet(self):return self.fault!='quiet'
 def run_contention_trial(self):
  self.calls+=1;self.child=Backend(self.fault);r=execute(self.child)
  r.update(profile=PROFILE,calibration_frames=2000,proof_frames=2000)
  if self.fault=='missing-cleanup':r.pop('retain_leases')
  return r
class LongLifecycle(unittest.TestCase):
 def test_executor_success(self):
  b=Backend();r=execute(b);self.assertTrue(r['status'].startswith('PASS_'));self.assertEqual(r['accounting']['unique']+r['accounting']['missing'],1600000);self.assertEqual(b.acks,[42])
 def test_executor_refusals(self):
  for f in ('partial','foreign','cancel','generator-late','finished-late','no-pressure','probe-late','pressure-late','recovery-invalid','native-error'):
   with self.subTest(fault=f):self.assertFalse(execute(Backend(f))['status'].startswith('PASS_'))
 def test_transaction(self):
  for f in (None,'cleanup','missing-cleanup','quiet','hash'):
   with self.subTest(fault=f),tempfile.TemporaryDirectory() as t:
    b=Model(f);r=transaction(b,Path(t)/'journal')
    self.assertEqual(b.undone,list(reversed(b.applied)))
    if f is None:self.assertTrue(r['status'].startswith('PASS_'));self.assertEqual(len(b.undone),12)
    elif f=='quiet':self.assertEqual(b.calls,0)
    else:self.assertTrue(r['retain_leases']);self.assertFalse(r['status'].startswith('PASS_'))
if __name__=='__main__':unittest.main()
