import copy,unittest
from kd09_generator_evidence import normalize
from kd09_sustained_contract import plan
class Evidence(unittest.TestCase):
 def test_records(self):
  p=plan('kd09-single-1s-20k')
  r=dict(status='CALIBRATION_CAPTURED_NOT_FORWARDING_SIGNOFF',cleanup='owned pktgen module unloaded',mode='single',source=p['source'],destination=p['destination'],count=20000,size_without_fcs=1514,requested_pps=20000,pairs=[[p['source'],p['destination']]],generator_result='Result: OK: 1000000(c250000+d750000) usec, 20000 (1514byte,0frags)\nerrors: 0\n')
  self.assertEqual(normalize(p,r,command_started_ns=1,command_ended_ns=1_300_000_001)['ended_ns'],1_000_000_000)
  for fault in ('burst','sum','ambiguous','errors','tuple','cleanup','commandshort','commandlate'):
   q=copy.deepcopy(r);end=1_300_000_001
   if fault=='burst':q['generator_result']=q['generator_result'].replace('1000000(c250000+d750000)','1000(c250+d750)')
   if fault=='sum':q['generator_result']=q['generator_result'].replace('d750000','d750100')
   if fault=='ambiguous':q['generator_result']+=q['generator_result']
   if fault=='errors':q['generator_result']=q['generator_result'].replace('errors: 0','errors: 1')
   if fault=='tuple':q['count']=100
   if fault=='cleanup':q['cleanup']='unknown'
   if fault=='commandshort':end=500_000_001
   if fault=='commandlate':end=4_000_000_001
   with self.subTest(fault=fault),self.assertRaises(ValueError):normalize(p,q,command_started_ns=1,command_ended_ns=end)
if __name__=='__main__':unittest.main()
