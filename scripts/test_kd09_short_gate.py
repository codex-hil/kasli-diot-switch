import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from kd09_short_stage import prerequisite,ShortBackend
from kd09_sustained_contract import plan
from audit_kd09_short import audit
ROOT=Path(__file__).resolve().parents[1];FIRST=ROOT/'evidence/kd09-cycle-ack-fixed-hardware-v1-2026-10-27'
class Gate(unittest.TestCase):
 def test_actual_cyclic_prerequisite(self):self.assertEqual(prerequisite(FIRST)['status'],'PINNED_CYCLE_V3_REVIEWED')
 def test_changed_or_wrong_plan_before_io(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t);(p/'audit.json').write_text('{}')
   with self.assertRaises(ValueError):prerequisite(p)
  with patch('kd09_short_stage.LiveBackend.__init__') as init:
   with self.assertRaises(ValueError):ShortBackend(plan('kd09-single-80k-100k',reviewed_1s=True),'unused','unused',0,'unused',FIRST)
   init.assert_not_called()
 def test_previous1514_trial_cannot_be_short60_pass(self):
  with self.assertRaises((ValueError,AssertionError)):audit(ROOT/'evidence/kd09-high-rate-hardware-v1-2026-10-27')
if __name__=='__main__':unittest.main()
