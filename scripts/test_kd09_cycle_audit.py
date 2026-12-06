import unittest
from pathlib import Path
from audit_kd09_cycle import audit
from replay_kd09_cycle_proofs import replay
ROOT=Path(__file__).resolve().parents[1]
class Audit(unittest.TestCase):
 def test_previous_single_and_quiet_not_cycle_pass(self):
  for name in ('kd09-long-hardware-v1-2026-10-27','kd09-fixture-v2-hardware-v1-2026-10-27'):
   with self.subTest(name=name):self.assertFalse(audit(ROOT/'evidence'/name)['status'].startswith('PASS'))
 def test_missing_three_proofs_rejected(self):
  with self.assertRaises(FileNotFoundError):replay(ROOT/'evidence/kd09-long-hardware-v1-2026-10-27/results/transaction/single-stage')
if __name__=='__main__':unittest.main()
