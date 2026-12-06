import copy,json,unittest
from pathlib import Path
from review_kd09_quiesce import review,ROOT
class Review(unittest.TestCase):
 def inputs(self):
  p=ROOT/'evidence/kd09-idle-hardware-v1-2026-10-27/results/idle';return [json.loads((p/n).read_text()) for n in ('static-0-inventory.json','static-0-nm.json')]
 def test_guard_preserved(self):
  r=review(*self.inputs());self.assertEqual(r['existing_runner_admission']['status'],'BLOCKED_EXISTING_BASELINE_GUARD');self.assertEqual(len(r['plan']['actions']),12);self.assertEqual(set(a['device'] for a in r['plan']['actions']),{'enp21s0','enp23s0','enp25s0'})
 def test_management_rejected(self):
  i,n=self.inputs();i['ports']['enp0s31f6']=copy.deepcopy(i['ports']['enp21s0'])
  with self.assertRaises(ValueError):review(i,n)
 def test_routed_or_addressed_rejected(self):
  for field,value in [('routes4','[{"dst":"default"}]'),('addresses','[{"addr_info":[{"family":"inet","scope":"global"}]}]')]:
   i,n=self.inputs();i['ports']['enp21s0']['commands'][field]['stdout']=value
   with self.assertRaises(ValueError):review(i,n)
if __name__=='__main__':unittest.main()
