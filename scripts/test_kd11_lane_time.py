import unittest
from kd11_lane_time import duration_ns,require_capture_tail
class Timing(unittest.TestCase):
 def test_actual_lanes(self):
  self.assertEqual([duration_ns(4096,100000,lane) for lane in range(8)],[3276800000,3686400000,4096000000,4505600000,4915200000,5324800000,5734400000,6144000000])
 def test_late_slow_lane_refused(self):
  self.assertTrue(require_capture_tail(4096,100000,6,0,6000000000))
  with self.assertRaises(ValueError):require_capture_tail(4096,100000,6,200000000,6000000000)
  with self.assertRaises(ValueError):require_capture_tail(4096,100000,7,0,6000000000)
 def test_native_cycle_limit(self):
  with self.assertRaises(ValueError):duration_ns(1000000,100000,0)
if __name__=='__main__':unittest.main()
