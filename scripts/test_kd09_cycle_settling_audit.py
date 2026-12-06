import unittest
from pathlib import Path
from audit_kd09_cycle_settling import audit
ROOT=Path(__file__).resolve().parents[1]
class Audit(unittest.TestCase):
 def test_failed_v1_never_relabelled(self):
  p=ROOT/'evidence/kd09-cycle-hardware-v1-2026-10-27';r=audit(p);self.assertEqual(r['status'],'REPLAYED_FIXTURE_FAILURE');self.assertNotIn('trial',r)
 def test_single_source_never_cycle_pass(self):
  r=audit(ROOT/'evidence/kd09-long-hardware-v1-2026-10-27');self.assertFalse(r['status'].startswith('PASS'))
if __name__=='__main__':unittest.main()
