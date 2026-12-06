#!/usr/bin/env python3
import unittest
from pathlib import Path
from audit_afxdp_capture import audit
class Audit(unittest.TestCase):
 def test_recorded_trial_boundaries(self):
  r=audit(Path(__file__).resolve().parents[1]/'evidence/afxdp-single-v2-hardware-2026-10-22')
  self.assertEqual(r['pre_generator_eof_delta'],[10,0,0]);self.assertEqual(r['whole_trial_eof_delta'],[27,24,1025])
  self.assertEqual(r['negative_nic_deltas'],dict(tx_queue_2_packets=-162,tx_queue_2_bytes=-51733,rx_queue_2_bytes=-19488))
  self.assertEqual(r['phases'][1]['link_masks'],[6,6,6]);self.assertEqual(r['phases'][2]['link_masks'],[7,7,7])
  self.assertEqual(r['phases'][2]['within_window_delta'],[8,0,0])
if __name__=='__main__':unittest.main(verbosity=2)
