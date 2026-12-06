import unittest
from unittest.mock import patch
import test_kd09_high_rate_candidate as fixtures
from kd09_high_rate_stage import HighRateStage,HighRateBackend,PROFILE
from kd09_sustained_contract import plan,grade

class Stage(unittest.TestCase):
    def test_stage_and_backend_validate_both_prerequisites(self):
        stage=HighRateStage(object(),fixtures.ROOT,fixtures.TRAFFIC,fixtures.FIXTURE)
        self.assertEqual(stage.profile(),plan(PROFILE,reviewed_1s=True))
        with patch('kd09_high_rate_stage.LiveBackend.__init__',return_value=None) as init:
            HighRateBackend(stage.profile(),'probe','directory',0,'proof',fixtures.TRAFFIC,fixtures.FIXTURE)
            self.assertEqual(init.call_count,1)
    def test_wrong_profile_before_backend_io(self):
        with patch('kd09_high_rate_stage.LiveBackend.__init__') as init:
            with self.assertRaises(ValueError):
                HighRateBackend(plan('kd09-single-1s-20k'),'probe','directory',0,'proof',fixtures.TRAFFIC,fixtures.FIXTURE)
            init.assert_not_called()
    def test_corrupt_prerequisite_before_backend_io(self):
        with patch('kd09_high_rate_stage.LiveBackend.__init__') as init:
            with self.assertRaises(ValueError):
                HighRateBackend(plan(PROFILE,reviewed_1s=True),'probe','directory',0,'proof',fixtures.FIXTURE,fixtures.TRAFFIC)
            init.assert_not_called()
    def test_duration_count_and_background_bounds(self):
        p=plan(PROFILE,reviewed_1s=True)
        g=dict(count=100000,size=1514,requested_pps=80000,started_ns=1,ended_ns=1250000001,sent=100000)
        r=dict(expected=100000,unique=100000,missing=0,duplicates=0,reordered=0,invalid_sequence=0,wrong_source=0,malformed_frames=0)
        args=dict(generator=g,receiver=r,rx_delta=[0,0,100000],tx_delta=[0,0,0],source_bank=2,link_reset_clean=True)
        grade(p,**args)
        for end in (1000000001,3250000002):
            with self.subTest(end=end),self.assertRaises(ValueError):grade(p,**dict(args,generator=dict(g,ended_ns=end)))
        with self.assertRaises(ValueError):grade(p,**dict(args,rx_delta=[0,0,100017]))
        with self.assertRaises(ValueError):grade(p,**dict(args,receiver=dict(r,unique=99999,missing=1)))

if __name__=='__main__':unittest.main()
