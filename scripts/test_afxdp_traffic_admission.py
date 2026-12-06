#!/usr/bin/env python3
import unittest
from afxdp_traffic_admission import admit,validate_trial
class Admission(unittest.TestCase):
    def test_valid(self):
        validate_trial('enp23s0','enp21s0',1000,60,1000);self.assertTrue(self.check())
    def check(self,**changes):
        n=dict(status='READY_FOR_BOUNDED_TRAFFIC',interface='enp21s0',queue=2,source_mac='00:11:22:33:44:55',expected=1000,size=60,monotonic_ns=1_000_000_000,receive_deadline_ns=6_000_000_000);n.update(changes)
        return admit(n,dst='enp21s0',source_mac='00:11:22:33:44:55',count=1000,size=60,now_ns=1_100_000_000)
    def test_bad_tuple(self):
        for k,v in dict(status='OLD',interface='enp23s0',queue=1,source_mac='other',expected=999,size=512).items():
            with self.subTest(k=k),self.assertRaises(ValueError):self.check(**{k:v})
    def test_bad_deadlines(self):
        for changes in ({'monotonic_ns':0},{'monotonic_ns':2_000_000_000},{'receive_deadline_ns':5_000_000_000},{'receive_deadline_ns':True}):
            with self.assertRaises(ValueError):self.check(**changes)
    def test_bad_trial(self):
        for args in [('enp0s31f6','enp21s0',1000,60,1000),('enp21s0','enp21s0',1000,60,1000),('enp23s0','enp21s0',1001,60,1000),('enp23s0','enp21s0',1000,60,10000)]:
            with self.assertRaises(ValueError):validate_trial(*args)
if __name__=='__main__':unittest.main(verbosity=2)
