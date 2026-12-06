#!/usr/bin/env python3
import unittest
from afxdp_sustained_plan import sustained_plan,admit_generation
class Plan(unittest.TestCase):
 def test_closed_bounds(self):
  p=sustained_plan();self.assertEqual(p['count']/p['pps'],10)
  self.assertEqual(p['source_count']*p['count'],p['total_unique'])
  self.assertLessEqual(p['estimated_wire_occupancy_bps'],1000000000)
  self.assertLessEqual((p['count']//8)+1,p['sequence_bitmap_bytes'])
  self.assertLess(p['baseline_windows']*p['baseline_capture_s']+p['baseline_overhead_allowance_s']+p['generator_command_timeout_s']+p['drain_reserve_s'],p['receive_ms']/1000)
  self.assertLess(p['final_snapshot_s'],p['private_ack_timeout_s'])
  for name in ('unknown','max-80k','min-80k-10s','max-80k-60s'):
   with self.assertRaises(ValueError):sustained_plan(name)
 def test_actual_margin_and_schema(self):
  self.assertEqual(admit_generation([13_000_000_000]*3,0)['command_timeout_s'],12)
  for ends,now in [([13_000_000_000]*3,1),([100_000_000_000,12_000_000_000,100_000_000_000],0),([],0),([True]*3,0),([20_000_000_000]*2,0),([20_000_000_000]*3,-1),([20_000_000_000]*3,False)]:
   with self.subTest(ends=ends,now=now),self.assertRaises(ValueError):admit_generation(ends,now)
if __name__=='__main__':unittest.main(verbosity=2)
