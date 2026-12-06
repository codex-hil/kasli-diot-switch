"""Historical raw archives must never become a new higher-rate PASS."""
import unittest
from pathlib import Path
from audit_kd09_high_rate import audit
ROOT=Path(__file__).resolve().parents[1]
class Audit(unittest.TestCase):
 def test_old_5s_without_preoperation_catalog_rejected(self):
  with self.assertRaises(ValueError):audit(ROOT/'evidence/kd09-quiesced-five-hardware-v1-2026-10-27')
 def test_no_generator_v2_not_traffic_pass(self):
  r=audit(ROOT/'evidence/kd09-fixture-v2-hardware-v1-2026-10-27')
  self.assertEqual(r['status'],'REPLAYED_FIXTURE_FAILURE')
  self.assertNotIn('trial',r)
if __name__=='__main__':unittest.main()
