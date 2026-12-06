import unittest
from kd09_cycle_deadlines import admit,admit_final
ENDS={'enp21s0':35000000000,'enp23s0':35500000000,'enp25s0':36000000000}
OWNERS={'enp21s0':41,'enp23s0':42,'enp25s0':43}
class Deadlines(unittest.TestCase):
 def test_exact_common_budget(self):
  r=admit(ENDS,21700000000,OWNERS);self.assertEqual(r['latest_ack_ns'],44000000000)
  with self.assertRaises(ValueError):admit(ENDS,21700000001,OWNERS)
 def test_wrong_missing_skew_duplicate_owner(self):
  for e in ({},dict(ENDS,enp25s0=36000000001),dict(ENDS,enp25s0=True)):
   with self.assertRaises(ValueError):admit(e,1,OWNERS)
  for o in ({},dict(OWNERS,enp25s0=42),dict(OWNERS,enp25s0=True)):
   with self.assertRaises(ValueError):admit(ENDS,1,o)
 def test_final_actual_time_and_foreign_owner(self):
  r=admit(ENDS,1,OWNERS);self.assertEqual(admit_final(r,37700000000,OWNERS),44000000000)
  for t in (35999999999,37700000001):
   with self.assertRaises(ValueError):admit_final(r,t,OWNERS)
  with self.assertRaises(ValueError):admit_final(r,36000000000,dict(OWNERS,enp21s0=99))
 def test_changed_receipt_rejected(self):
  r=admit(ENDS,1,OWNERS);r['latest_ack_ns']+=1
  with self.assertRaises(ValueError):admit_final(r,36000000000,OWNERS)
if __name__=='__main__':unittest.main()
