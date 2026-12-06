#!/usr/bin/env python3
import unittest
from pathlib import Path
from make_tcam_observer import architecture_only,CORE,TABLE
class Observer(unittest.TestCase):
 def test_preserves_architectures(self):
  root=Path(__file__).resolve().parents[1]
  for name,observer in (('tcam_core',CORE),('tcam_table',TABLE)):
   source=(root/f'adapters/satcat5/{name}.vhd').read_text()
   clone=architecture_only(source,name)
   actual=clone.split(f'architecture {name}_observed of {name} is',1)[1]
   actual=actual.replace('\n'+observer+'\n','',1).replace(f'end {name}_observed;',f'end {name};')
   self.assertEqual(actual,source.split(f'architecture {name} of {name} is',1)[1])
   self.assertNotIn('<=',observer);self.assertNotIn(f'entity {name} is',clone)
if __name__=='__main__':unittest.main(verbosity=2)
