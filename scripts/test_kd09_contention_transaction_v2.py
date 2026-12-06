"""Real contention executor + V2 journal, synthetic device observations."""
import tempfile,unittest
from pathlib import Path
import test_kd09_fixture_transaction_v2 as fixture
from test_kd09_contention_v2 import Model as Backend
from kd09_contention_executor_v2 import execute as child
from kd09_contention_transaction_v2 import execute
from kd09_contention_generator import PROFILE
class Model(fixture.Model):
 def __init__(self,fault=None):super().__init__(fault);self.trial_calls=0;self.child=None
 def quiet(self):return self.fault!='quiet'
 def run_contention_trial(self):
  self.trial_calls+=1;self.child=Backend(self.fault);r=child(self.child)
  r.update(profile='wrong' if self.fault=='wrong-profile' else PROFILE,calibration_frames=2000,proof_frames=2000)
  if self.fault=='missing-cleanup':r.pop('retain_leases')
  return r
class Transaction(unittest.TestCase):
 def case(self,fault=None):
  b=Model(fault)
  with tempfile.TemporaryDirectory() as t:r=execute(b,Path(t)/'journal')
  self.assertEqual(b.undone,list(reversed(b.applied)))
  return b,r
 def test_success(self):
  b,r=self.case();self.assertEqual(r['status'],'PASS_CONTENTION_V2_CONFIGURED_PROFILES_CONFIGURATION_RESTORED');self.assertEqual(len(b.undone),12);self.assertEqual(b.child.acks,[42]);self.assertFalse(r['exact_runtime_restored'])
 def test_fail_restore(self):
  for f in ('hash','unknown','undo'):
   b,r=self.case(f);self.assertTrue(r['retain_leases']);self.assertEqual(r['status'],'FAIL_RESTORATION')
 def test_child_unknown(self):
  for f in ('cleanup','missing-cleanup'):
   b,r=self.case(f);self.assertTrue(r['retain_leases']);self.assertTrue(r['child_cleanup_unknown']);self.assertEqual(len(r['restore_observations']),2)
 def test_known_failure_restores(self):
  for f in ('partial','cancel','foreign','wrong-profile','recovery-invalid','finished-late'):
   with self.subTest(f=f):
    b,r=self.case(f);self.assertEqual(r['status'],'FAIL_TEST_RESTORED');self.assertFalse(r['retain_leases'])
 def test_not_quiet_no_load(self):
  for f in ('quiet','observer','timeout'):
   b,r=self.case(f);self.assertEqual(b.trial_calls,0);self.assertFalse(r['status'].startswith('PASS'))
if __name__=='__main__':unittest.main()
