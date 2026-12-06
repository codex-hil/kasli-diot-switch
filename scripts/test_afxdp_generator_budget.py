#!/usr/bin/env python3
import unittest
from afxdp_generator_budget import generator_budget
class Budget(unittest.TestCase):
 def test_topology_bounds(self):
  self.assertEqual(generator_budget('cycle',[4_000_000_000]*3,0)['command_timeout_s'],3)
  self.assertEqual(generator_budget('duplex',[4_000_000_000]*2,0)['command_timeout_s'],2)
 def test_refuses_missing_late_foreign(self):
  for mode,ends,now in [('cycle',[3_999_999_999]*3,0),('cycle',[10_000_000_000,3_000_000_000,10_000_000_000],0),('cycle',[],0),('cycle',[True],0),('other',[10_000_000_000],0),('duplex',[2_999_999_999]*2,0)]:
   with self.subTest(mode=mode,ends=ends),self.assertRaises(ValueError):generator_budget(mode,ends,now)
if __name__=='__main__':unittest.main(verbosity=2)
