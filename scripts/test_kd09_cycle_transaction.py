"""Actual injected cycle lifecycle + actual V2 journal, synthetic hardware callbacks."""
import tempfile,unittest
from pathlib import Path
import test_kd09_fixture_transaction_v2 as fixture
import test_kd09_cycle_executor as lifecycle
from kd09_cycle_executor import execute as cycle
from kd09_cycle_transaction import execute
class Model(fixture.Model):
 def __init__(self,fault=None):super().__init__(fault);self.trial_calls=0;self.child=None
 def quiet(self):return self.fault!='quiet'
 def run_cycle_trial(self):
  self.trial_calls+=1;self.child=lifecycle.Model(self.fault);r=cycle(self.child)
  r.update(profile='wrong' if self.fault=='wrong_profile' else 'kd09-cycle-800k-80k-10s',calibration_frames=3000,proof_frames=3000)
  if self.fault=='missing_cleanup':r.pop('retain_leases')
  return r
class Transaction(unittest.TestCase):
 def case(self,fault):
  b=Model(fault)
  with tempfile.TemporaryDirectory() as t:r=execute(b,Path(t)/'journal')
  self.assertEqual(b.undone,list(reversed(b.applied)))
  return b,r
 def test_success(self):
  b,r=self.case(None);self.assertEqual(r['status'],'PASS_CYCLE80K_V2_CONFIGURED_PROFILES_CONFIGURATION_RESTORED');self.assertEqual(len(b.undone),12);self.assertEqual(len(b.child.acks),3);self.assertFalse(r['exact_runtime_restored'])
 def test_unknown_child_retained_even_after_config_restore(self):
  for f in ('cleanup','missing_cleanup'):
   b,r=self.case(f)
   with self.subTest(f=f):self.assertTrue(r['child_cleanup_unknown']);self.assertTrue(r['retain_leases']);self.assertEqual(len(r['restore_observations']),2);self.assertFalse(r['status'].startswith('PASS'))
 def test_partial_cancel_raw_or_wrong_receipt_restores(self):
  for f in ('partial','cancel','raw','wrong_profile'):
   b,r=self.case(f)
   with self.subTest(f=f):self.assertEqual(r['status'],'FAIL_TEST_RESTORED');self.assertFalse(r['retain_leases']);self.assertEqual(b.child.cleaned,list(reversed(b.child.started)))
 def test_no_quiet_no_load(self):
  for f in ('quiet','observer','timeout'):
   b,r=self.case(f)
   with self.subTest(f=f):self.assertEqual(b.trial_calls,0);self.assertFalse(r['status'].startswith('PASS'))
 def test_config_failure_retains(self):
  for f in ('hash','unknown','undo'):
   b,r=self.case(f)
   with self.subTest(f=f):self.assertTrue(r['retain_leases']);self.assertEqual(r['status'],'FAIL_RESTORATION')
if __name__=='__main__':unittest.main()
