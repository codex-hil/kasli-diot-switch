#!/usr/bin/env python3
import unittest
from unittest.mock import patch
from afxdp_load_profiles import PROFILES,profile_values
from afxdp_traffic_admission import validate_trial
class Profiles(unittest.TestCase):
 def test_all(self):
  for name in PROFILES:
   p=profile_values(name);validate_trial('enp23s0','enp21s0',**p,profile=name)
   self.assertLessEqual(p['count'],100000);self.assertLessEqual(p['count']/p['pps'],1)
   for key in p:
    wrong=dict(p);wrong[key]+=1
    with self.assertRaises(ValueError):validate_trial('enp23s0','enp21s0',**wrong,profile=name)
 def test_80k_wire_bounds(self):
  self.assertEqual(profile_values('max-80k'),dict(count=80000,size=1514,pps=80000))
  self.assertEqual(80000*(1514+24)*8,984320000)
  for size in (60,512,1514):
   with patch.dict(PROFILES,{'bad':(80000,size,80000)}):validate_trial('enp23s0','enp21s0',80000,size,80000,profile='bad')
  for pps in (81275,100000):
   with patch.dict(PROFILES,{'bad':(80000,1514,pps)}):
    with self.assertRaises(ValueError):profile_values('bad')
 def test_unsafe_profile_definitions(self):
  for triple in ((100001,60,100001),(50000,1514,100000),(50000,60,49999),(0,60,1000),(1000,60,0),(True,60,1000),(1000,61,1000)):
   with self.subTest(triple=triple),patch.dict(PROFILES,{'unsafe':triple}):
    with self.assertRaises(ValueError):profile_values('unsafe')
 def test_unknown_and_management(self):
  with self.assertRaises(ValueError):profile_values('wire-rate')
  with self.assertRaises(ValueError):validate_trial('enp0s31f6','enp21s0',**profile_values('min-10k'),profile='min-10k')
  with self.assertRaises(ValueError):validate_trial('enp23s0','enp21s0',10000,60,10000)
if __name__=='__main__':unittest.main(verbosity=2)
