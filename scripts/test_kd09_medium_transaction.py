"""V2 catalog + real journal rollback with synthetic traffic, no hardware."""
import tempfile
import unittest
from pathlib import Path
import test_kd09_fixture_transaction_v2 as fixture
from kd09_medium_transaction import execute
from afxdp_fanin_executor import CleanupUnknown

class Model(fixture.Model):
    def __init__(self, fault=None):
        super().__init__(fault);self.trial_calls=0
    def quiet(self):return self.fault!='quiet'
    def run_single_trial(self):
        self.trial_calls+=1
        if self.fault=='child_unknown':raise CleanupUnknown('child ownership unknown')
        if self.fault=='trial_error':raise ValueError('traffic failed')
        return dict(pass_=True, **{'pass':True}, traffic_generated=True,
                    profile='wrong' if self.fault=='wrong_profile' else 'kd09-single-512b-100k-80k',
                    count=100000,calibration_frames=1000,proof_frames=1000,
                    result=dict(status='PASS_OFFLINE_LOSSLESS_SUSTAINED_ACCOUNTING',count=100000))

class Transaction(unittest.TestCase):
    def case(self, fault):
        b=Model(fault)
        with tempfile.TemporaryDirectory() as t:r=execute(b,Path(t)/'journal')
        self.assertEqual(b.undone,list(reversed(b.applied)))
        return b,r
    def test_success_known_inactive_activation(self):
        b,r=self.case(None)
        self.assertEqual(r['status'],'PASS_MEDIUM512_V2_CONFIGURED_PROFILES_CONFIGURATION_RESTORED')
        self.assertEqual(b.trial_calls,1);self.assertEqual(len(b.undone),12)
        self.assertFalse(r['exact_runtime_restored']);self.assertFalse(r['retain_leases'])
    def test_quiet_failure_no_traffic(self):
        for f in ('quiet','observer','timeout'):
            with self.subTest(f=f):
                b,r=self.case(f);self.assertEqual(b.trial_calls,0)
                self.assertFalse(r['status'].startswith('PASS'))
    def test_trial_failed_and_child_unknown_retained(self):
        for f in ('trial_error','wrong_profile','child_unknown'):
            with self.subTest(f=f):
                b,r=self.case(f);self.assertEqual(b.trial_calls,1)
                self.assertEqual(r['status'],'FAIL_TEST_RESTORED')
                self.assertEqual(r['retain_leases'],f=='child_unknown')
    def test_restore_failure_retains(self):
        for f in ('hash','unknown','undo'):
            with self.subTest(f=f):
                b,r=self.case(f);self.assertEqual(r['status'],'FAIL_RESTORATION')
                self.assertTrue(r['retain_leases'])
    def test_missing_preoperation_catalog_no_changes(self):
        b=Model('missing')
        with tempfile.TemporaryDirectory() as t,self.assertRaises(ValueError):execute(b,Path(t)/'journal')
        self.assertFalse(b.applied)

if __name__=='__main__':unittest.main()
