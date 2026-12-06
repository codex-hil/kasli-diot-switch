import tempfile,unittest
from pathlib import Path
from kd09_cycle_proofs import validate,recheck
from afxdp_sustained_plan import SUSTAINED_PAIRS
class Proofs(unittest.TestCase):
 def test_three_reviews_and_change_or_age_rejected(self):
  with tempfile.TemporaryDirectory() as t:
   paths={};calls=[]
   for i,(s,_) in enumerate(SUSTAINED_PAIRS):
    p=Path(t)/str(i);p.mkdir();(p/'summary.json').write_text('synthetic');paths[s]=p
   def review(p,s,d,v):calls.append((s,d,v));return 1
   r=validate(paths,review=review);self.assertEqual(calls,[(s,d,9) for s,d in SUSTAINED_PAIRS]);self.assertTrue(recheck(r))
   with self.assertRaises(ValueError):recheck(r,now_ns=r['reviewed_unix_ns']+300000000001)
   next(iter(paths.values())).joinpath('summary.json').write_text('changed')
   with self.assertRaises(ValueError):recheck(r)
 def test_missing_shared_directory_or_unqualified_queue(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t);(p/'raw').write_text('synthetic');paths={s:p for s,_ in SUSTAINED_PAIRS}
   with self.assertRaises(ValueError):validate(paths,review=lambda *a:1)
   with self.assertRaises(ValueError):validate({},review=lambda *a:1)
   paths={}
   for i,(s,_) in enumerate(SUSTAINED_PAIRS):
    d=p/str(i);d.mkdir();(d/'summary.json').write_text('synthetic');paths[s]=d
   with self.assertRaises(ValueError):validate(paths,review=lambda *a:0)
if __name__=='__main__':unittest.main()
