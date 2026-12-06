import tempfile,unittest
from pathlib import Path
from kd09_contention_proofs import validate,recheck
class Proofs(unittest.TestCase):
 def test_recheck_and_mutation(self):
  with tempfile.TemporaryDirectory() as d:
   paths={}
   for s in ('enp23s0','enp25s0'):
    p=Path(d)/s;p.mkdir();(p/'summary.json').write_text('{}');paths[s]=p
   r=validate(paths,review=lambda *a:1);self.assertTrue(recheck(r))
   (paths['enp25s0']/'extra').write_text('changed')
   with self.assertRaises(ValueError):recheck(r)
 def test_split_queues_refused(self):
  with tempfile.TemporaryDirectory() as d:
   paths={}
   for s in ('enp23s0','enp25s0'):
    p=Path(d)/s;p.mkdir();(p/'summary.json').write_text('{}');paths[s]=p
   with self.assertRaises(ValueError):validate(paths,review=lambda p,s,*a:1 if s=='enp23s0' else 2)
if __name__=='__main__':unittest.main()
