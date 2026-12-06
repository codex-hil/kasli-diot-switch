import unittest
from kd09_contention_deadlines import generation,post_pressure
class Deadlines(unittest.TestCase):
 def args(self):return dict(owned=42,observed_owner=42,attached=True)
 def test_generation(self):
  r=generation(15450000000,20000000000,baseline_settled=True,**self.args())
  self.assertEqual(r['generator_deadline_ns'],18700000000)
  with self.assertRaises(ValueError):generation(15450000001,20000000000,baseline_settled=True,**self.args())
 def test_postpressure(self):
  r=post_pressure(20000000000,20000000000,stage='FINISHED_ATTACHED',**self.args())
  self.assertLessEqual(r['recovery_capture_deadline_ns'],r['private_ack_deadline_ns'])
 def test_late(self):
  with self.assertRaises(ValueError):post_pressure(20150000001,20000000000,stage='FINISHED_ATTACHED',**self.args())
 def test_owner_stage(self):
  for change in [dict(owned=0),dict(observed_owner=43),dict(attached=False),dict(owned=True)]:
   a=self.args();a.update(change)
   with self.assertRaises(ValueError):post_pressure(20000000000,20000000000,stage='FINISHED_ATTACHED',**a)
  with self.assertRaises(ValueError):post_pressure(19999999999,20000000000,stage='FINISHED_ATTACHED',**self.args())
  with self.assertRaises(ValueError):post_pressure(20000000000,20000000000,stage='READY',**self.args())
if __name__=='__main__':unittest.main()
