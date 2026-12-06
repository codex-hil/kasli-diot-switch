#!/usr/bin/env python3
import unittest
from pathlib import Path
from make_mac_observer import architecture_only,OBSERVER
class Observer(unittest.TestCase):
 def test_preserves_original_architecture(self):
  source=(Path(__file__).resolve().parents[1]/'adapters/satcat5/mac_lookup.vhd').read_text()
  clone=architecture_only(source)
  actual=clone.split('architecture mac_lookup_observed of mac_lookup is',1)[1]
  actual=actual.replace('\n'+OBSERVER+'\n','',1).replace('end mac_lookup_observed;','end mac_lookup;')
  self.assertEqual(actual,source.split('architecture mac_lookup of mac_lookup is',1)[1])
  self.assertNotIn('entity mac_lookup is',clone);self.assertNotIn('<=',OBSERVER)
 def test_reports_are_bounded(self):
  self.assertIn('reports < 128',OBSERVER)
if __name__=='__main__':unittest.main(verbosity=2)
