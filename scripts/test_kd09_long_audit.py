"""Prior finite traffic cannot be relabelled as800k long-stage qualification."""
import unittest
from pathlib import Path
from audit_kd09_long import audit
ROOT=Path(__file__).resolve().parents[1]
class Audit(unittest.TestCase):
 def test_100k80k_not_long800k(self):
  with self.assertRaises(AssertionError):audit(ROOT/'evidence/kd09-high-rate-hardware-v1-2026-10-27')
 def test_no_generator_not_long800k(self):
  r=audit(ROOT/'evidence/kd09-fixture-v2-hardware-v1-2026-10-27');self.assertNotIn('trial',r);self.assertFalse(r['status'].startswith('PASS'))
if __name__=='__main__':unittest.main()
