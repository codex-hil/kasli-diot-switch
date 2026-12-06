import copy,unittest
from kd11_extended_traffic import CASES,COUNT,PERIOD,expected,assess
from kd11_protocol import COUNTERS
from kd11_lane_time import duration_ns
class Accounting(unittest.TestCase):
 def inputs(self,case):
  lane=case['lane'];count=case['count']
  final=dict(analyzer_complete=True,analyzer_armed=False,analyzer_busy=False,run=case['run'],counters={k:(count if k in ('total','good') else 0) for k in COUNTERS},source_good=[count if i==lane else 0 for i in range(11)],source_last=[count if i==lane else 0 for i in range(11)])
  return [expected(case)]*3,final,dict(sent=count,generator_rejected=0,generator_busy=False,commands_rejected=0)
 def test_all_cases_fit_bounded_generator_and_window(self):
  self.assertEqual(len(CASES),24);self.assertEqual(sum(c['count']*3 for c in CASES),9216)
  for c in CASES:
   self.assertLessEqual(COUNT*PERIOD,2_000_000_000);self.assertLess(duration_ns(COUNT,PERIOD,c['lane'])/1e9,2)
   self.assertTrue(assess(c,*self.inputs(c)))
 def test_missing_duplicate_reordered_and_payload_mutation_refused(self):
  c=CASES[-1]
  for fault in ('missing','duplicate','reorder','payload'):
   with self.subTest(fault=fault):
    seen,final,gen=copy.deepcopy(self.inputs(c));seen=[list(x) for x in seen]
    if fault=='missing':seen[1].pop()
    elif fault=='duplicate':seen[1].append(seen[1][-1])
    elif fault=='reorder':seen[1][0],seen[1][1]=seen[1][1],seen[1][0]
    else:seen[1][0]=seen[1][0][:-1]+bytes([seen[1][0][-1]^1])
    with self.assertRaises(ValueError):assess(c,seen,final,gen)
 def test_every_error_counter_refused(self):
  c=CASES[0]
  for key in COUNTERS[2:]:
   seen,final,gen=self.inputs(c);final['counters'][key]=1
   with self.subTest(key=key),self.assertRaises(ValueError):assess(c,seen,final,gen)
 def test_generator_sent_rejected_busy_refused(self):
  c=CASES[0]
  for key,value in (('sent',127),('generator_rejected',1),('generator_busy',True),('commands_rejected',1)):
   seen,final,gen=self.inputs(c);gen[key]=value
   with self.subTest(key=key),self.assertRaises(ValueError):assess(c,seen,final,gen)
if __name__=='__main__':unittest.main()
