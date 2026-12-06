import copy,json,unittest
from pathlib import Path
from analyze_kd09_queue_history import facts
class History(unittest.TestCase):
 def setUp(self):self.h=json.loads((Path(__file__).resolve().parents[1]/'evidence/kd09-recovery-hardware-v1-2026-10-26/results/overload/history-assembled.json').read_text())
 def test_actual(self):self.assertEqual(facts(self.h)['unsafe_to_reject_cycles'],37)
 def test_corruption(self):
  for mutation in ('missing','session','clock','terminal','geometry','wrapped'):
   h=copy.deepcopy(self.h)
   if mutation=='missing':h['rows'].pop(3)
   if mutation=='session':h['rows'][3]['session']+=1
   if mutation=='clock':h['rows'][3]['cycle']=h['rows'][2]['cycle']-1
   if mutation=='terminal':h['rows'][-1]['event']=0
   if mutation=='geometry':h['rows'][-1]['free']=1000
   if mutation=='wrapped':h['wrapped']=True
   with self.subTest(mutation=mutation),self.assertRaises(ValueError):facts(h)
if __name__=='__main__':unittest.main()
