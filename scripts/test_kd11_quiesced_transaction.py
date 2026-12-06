"""Finite receipt/refusal and host rollback with an offline backend."""
import tempfile,unittest
from pathlib import Path
from test_kd09_fixture_transaction_v2 import Model
from kd11_quiesced_transaction import execute
class Transaction(unittest.TestCase):
 def run_case(self,fault=None):
  b=Model('observer' if fault=='quiet' else None);b.child_cleanup_unknown=False;calls=[]
  def child():
   calls.append(True)
   if fault=='exception':raise RuntimeError('child stopped')
   b.child_cleanup_unknown=fault=='unknown'
   return dict(status='PASS_FINITE_KD11_TRIAL_KD09_RESTORED',trial_passed=True,restored_kd09=fault!='restore',traffic=dict(status='PASS8_GENERATORS8_ANALYZERS_72_NIC_DATA_FRAMES_24_REPLIES',lanes=[{}]*(7 if fault=='partial' else 8)))
  b.run_kd11_trial=child
  with tempfile.TemporaryDirectory() as d:r=execute(b,Path(d)/'journal')
  self.assertEqual(len(b.applied),12);self.assertEqual(b.undone,list(reversed(b.applied)))
  return r,calls
 def test_success(self):self.assertEqual(self.run_case()[0]['status'],'PASS_KD11_FINITE8_AND_HOST_CONFIGURATION_RESTORED')
 def test_partial_or_failed_restore_refused(self):
  for fault in ('partial','restore','exception'):
   with self.subTest(fault=fault):self.assertEqual(self.run_case(fault)[0]['status'],'FAIL_TEST_RESTORED')
 def test_quiet_failure_never_programs(self):
  r,calls=self.run_case('quiet');self.assertEqual(calls,[]);self.assertEqual(r['status'],'FAIL_TEST_RESTORED')
 def test_unknown_cleanup_retains_leases_and_no_pass(self):
  r,_=self.run_case('unknown');self.assertTrue(r['retain_leases']);self.assertEqual(r['status'],'FAIL_CHILD_CLEANUP_UNKNOWN_RETAIN_LEASES')
if __name__=='__main__':unittest.main()
