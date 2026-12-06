#!/usr/bin/env python3
import unittest
from review_full11_wrap import pulse_width
class Pulse(unittest.TestCase):
 def sample(self,tail):return 'WNS(ns) TNS(ns) ...\n------- -------\n0.3 0 0 100 0.1 0 0 100 '+tail+'\n'
 def test_valid(self):self.assertTrue(pulse_width(self.sample('2 0 0 200'))['passed'])
 def test_failed_pulse(self):self.assertFalse(pulse_width(self.sample('-0.1 -1 2 200'))['passed'])
 def test_missing_pulse_is_not_pass(self):
  for text in ('',self.sample('2 0')):
   with self.assertRaises(ValueError):pulse_width(text)
if __name__=='__main__':unittest.main(verbosity=2)
