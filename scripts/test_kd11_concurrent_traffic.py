import copy,unittest
from kd11_concurrent_traffic import assess
from kd11_protocol import COUNTERS
from plan_kd11_concurrent import plan
from virtual_traffic_vectors import frame
class Concurrent(unittest.TestCase):
 def inputs(self,c):
  count=c['count_per_source'];sources=c['sources'];rows=[frame(i,c['run'],seq,c['size'],b'\xff'*6)[8:-4] for seq in range(1,count+1) for i in sources]
  seen=[list(rows) for _ in range(3)]
  final=dict(analyzer_complete=True,analyzer_armed=False,analyzer_busy=False,run=c['run'],counters={k:(count*7 if k in ('total','good') else 0) for k in COUNTERS},source_good=[count if i in sources else 0 for i in range(11)],source_last=[count if i in sources else 0 for i in range(11)])
  generators={i:dict(sent=count,generator_rejected=0,generator_busy=False,commands_rejected=0) for i in sources};busy={i:dict(generator_busy=True) for i in sources};intervals=[{i:[10+i,100+i] for i in sources} for _ in range(3)]
  return seen,final,generators,busy,1_000_000,intervals
 def test_all_cases_interleaved_payload_conservation(self):
  for c in plan()['cases']:
   with self.subTest(case=c):self.assertTrue(assess(c,*self.inputs(c)))
 def test_no_concurrency_proof_refused(self):
  c=plan()['cases'][0]
  for fault in ('late','idle','sequential'):
   x=list(self.inputs(c))
   if fault=='late':x[4]=250_000_001
   elif fault=='idle':x[3][c['sources'][0]]['generator_busy']=False
   else:x[5][0]={i:[i*100,i*100+10] for i in c['sources']}
   with self.subTest(fault=fault),self.assertRaises(ValueError):assess(c,*x)
 def test_drop_duplicate_reorder_bad_count_refused(self):
  c=plan()['cases'][0]
  for fault in ('drop','duplicate','reorder','source-count','foreign','generator'):
   x=list(self.inputs(c))
   if fault=='drop':x[0][1].pop()
   elif fault=='duplicate':x[0][1].append(x[0][1][-1])
   elif fault=='reorder':x[0][1][0],x[0][1][7]=x[0][1][7],x[0][1][0]
   elif fault=='source-count':x[1]['source_good'][c['sources'][0]]-=1
   elif fault=='foreign':x[1]['counters']['foreign']=1
   else:x[2][c['sources'][0]]['sent']-=1
   with self.subTest(fault=fault),self.assertRaises(ValueError):assess(c,*x)
if __name__=='__main__':unittest.main()
