import json,tempfile,unittest
from pathlib import Path
import test_kd09_disconnected_io as fixture
from kd09_profiled_observation import ProfiledAdapter
class Observation(unittest.TestCase):
 def create(self,d,catalog):
  old=fixture.IO().make(d)
  return ProfiledAdapter(configured_profiles=lambda:catalog,run=old.run,inventory=old.inventory,profiles=lambda:{'/configured':'a'*64},quiet_check=old.quiet_check,observer=old.observer,directory=d,clock=old.clock,pause=old.pause)
 def test_metadata_persisted(self):
  with tempfile.TemporaryDirectory() as t:
   d=Path(t);b=self.create(d,{'offline':dict(path='/configured',sha256='a'*64)})
   r=b.observe('baseline1');self.assertEqual(r['catalog_phase'],'baseline1');self.assertEqual(json.loads((d/'baseline1.json').read_text()),r)
 def test_race_rejects_before_return(self):
  with tempfile.TemporaryDirectory() as t:
   d=Path(t);b=self.create(d,{'offline':dict(path='/configured',sha256='b'*64)})
   with self.assertRaises(ValueError):b.observe('baseline1')
   partial=json.loads((d/'baseline1.json').read_text());self.assertNotIn('catalog_version',partial)
if __name__=='__main__':unittest.main()
