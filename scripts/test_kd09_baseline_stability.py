import copy,json,unittest
from pathlib import Path
from kd09_baseline_stability import classify,review,observe_three
ROOT=Path(__file__).resolve().parents[1]
class Stability(unittest.TestCase):
 def sample(self,mixed=False):
  folder='kd09-disconnected-hardware-v1-2026-10-27' if mixed else 'kd09-idle-hardware-v1-2026-10-27'
  p=ROOT/'evidence'/folder/'results'
  if mixed:return json.loads((p/'transaction/baseline1.json').read_text())
  p=p/'idle';return dict(monotonic_ns=0,inventory=json.loads((p/'static-0-inventory.json').read_text()),nm=json.loads((p/'static-0-nm.json').read_text()),profiles={},management={'offline':'example'})
 def triple(self,mixed=False):
  return [dict(copy.deepcopy(self.sample(mixed)),monotonic_ns=i*5_000_000_000) for i in range(3)]
 def test_disconnected_candidate(self):self.assertEqual(review(self.triple())['status'],'OBSERVED_BASELINE_CANDIDATE_NOT_EXECUTION_ADMISSION')
 def test_mixed_remains_rejected_even_repeated(self):self.assertEqual(review(self.triple(True))['status'],'NO_STABLE_ELIGIBLE_BASELINE_OBSERVED')
 def test_stale_and_short(self):
  for samples in (self.triple()[:2],[dict(x,monotonic_ns=0) for x in self.triple()]):
   with self.assertRaises(ValueError):review(samples)
 def test_policy_changes(self):
  for k in ('profiles','management'):
   rows=self.triple();rows[-1][k]={'changed':True};self.assertEqual(review(rows)['status'],'NO_STABLE_ELIGIBLE_BASELINE_OBSERVED')
 def test_exact_three_no_retry(self):
  class Fake:
   def __init__(self):self.labels=[];self.t=0;self.saved=None
   def observe(s,label):s.labels.append(label);return dict(self.sample(True),monotonic_ns=s.t)
   def wait_until(s,t):s.t=t
   def save(s,r):s.saved=r
  b=Fake();r=observe_three(b);self.assertEqual(len(b.labels),3);self.assertEqual(r['status'],'NO_STABLE_ELIGIBLE_BASELINE_OBSERVED')
if __name__=='__main__':unittest.main()
