"""Journaled fixture + mocked closed traffic receipt, no hardware."""
import tempfile,unittest
from pathlib import Path
from test_kd09_fixture_transaction import Dynamic
from kd09_quiesced_five_transaction import execute
from afxdp_fanin_executor import CleanupUnknown
class Model(Dynamic):
 def __init__(self,fault=None):super().__init__(fault);self.trial_calls=0
 def run_single_trial(self):
  self.trial_calls+=1
  if self.fault=='child_unknown':raise CleanupUnknown('owned receiver unknown')
  if self.fault=='trial_error':raise ValueError('background22>16')
  return {'pass':True,'traffic_generated':True,'profile':'wrong' if self.fault=='wrong_profile' else 'kd09-single-5s-20k','count':100000,'calibration_frames':1000,'proof_frames':1000,'result':{'status':'PASS_OFFLINE_LOSSLESS_SUSTAINED_ACCOUNTING','count':100000}}
class Trial(unittest.TestCase):
 def case(self,f):
  b=Model(f)
  with tempfile.TemporaryDirectory() as t:r=execute(b,Path(t)/'journal')
  self.assertEqual(b.undone,list(reversed(b.applied)));return b,r
 def test_success(self):b,r=self.case(None);self.assertEqual(r['status'],'PASS_QUIESCED_SINGLE_5S_CONFIGURATION_DYNAMIC_REPORTED');self.assertEqual(b.trial_calls,1);self.assertTrue(r['plan']['traffic'])
 def test_quiet_failure_prevents_traffic(self):
  for f in ('quiet','observer'):
   b,r=self.case(f);self.assertEqual(b.trial_calls,0);self.assertEqual(r['status'],'FAIL_TEST_RESTORED')
 def test_trial_failures_and_unknown_retained(self):
  for f in ('trial_error','wrong_profile','child_unknown'):
   b,r=self.case(f);self.assertEqual(b.trial_calls,1);self.assertEqual(r['status'],'FAIL_TEST_RESTORED');self.assertEqual(r['retain_leases'],f=='child_unknown')
 def test_restore_failure_even_after_trial_success(self):b,r=self.case('profile');self.assertEqual(r['status'],'FAIL_RESTORATION');self.assertTrue(r['retain_leases'])
if __name__=='__main__':unittest.main()
