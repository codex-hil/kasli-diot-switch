import copy,unittest
from kd09_sustained_contract import plan,admit,grade,NATIVE_SHA
class Contract(unittest.TestCase):
 def setUp(self):
  self.p=plan('kd09-single-1s-20k');self.a=dict(now_ns=1,deadline_ns=20_000_000_000,owned=23,observed_owner=23,baseline_settled=True,queue=1,native_sha256=NATIVE_SHA)
  self.g=dict(generator=dict(count=20000,size=1514,requested_pps=20000,started_ns=10,ended_ns=1_000_000_010,sent=20000),receiver=dict(expected=20000,unique=20000,missing=0,duplicates=0,reordered=0,invalid_sequence=0,wrong_source=0,malformed_frames=0),rx_delta=[0,0,20000],tx_delta=[0,0,0],source_bank=2,link_reset_clean=True)
 def test_valid(self):
  admit(self.p,**self.a);self.assertEqual(grade(self.p,**self.g)['count'],20000)
 def test_staging(self):
  with self.assertRaises(ValueError):plan('kd09-single-5s-20k')
  p=plan('kd09-single-5s-20k',reviewed_1s=True);admit(p,**self.a)
  g=copy.deepcopy(self.g);g['generator'].update(count=100000,sent=100000,ended_ns=5_000_000_010);g['receiver'].update(expected=100000,unique=100000);g['rx_delta'][2]=100000;grade(p,**g)
 def test_admission_failures(self):
  for k,v in [('owned',0),('observed_owner',24),('baseline_settled',False),('queue',0),('queue',True),('native_sha256','wrong'),('deadline_ns',8_000_000_000),('now_ns',-1)]:
   a=dict(self.a);a[k]=v
   with self.subTest(k=k),self.assertRaises(ValueError):admit(self.p,**a)
 def test_accounting_failures(self):
  for case in ('burst','slow','sent','missing','duplicate','reorder','malformed','counter_reset','overflow','background','link','bank'):
   g=copy.deepcopy(self.g)
   if case=='burst':g['generator']['ended_ns']=1000
   if case=='slow':g['generator']['ended_ns']=4_000_000_010
   if case=='sent':g['generator']['sent']-=1
   if case=='missing':g['receiver'].update(unique=19999,missing=1)
   if case=='duplicate':g['receiver']['duplicates']=1
   if case=='reorder':g['receiver']['reordered']=1
   if case=='malformed':g['receiver']['malformed_frames']=1
   if case=='counter_reset':g['rx_delta'][2]=-1
   if case=='overflow':g['tx_delta'][0]=1
   if case=='background':g['rx_delta'][0]=17
   if case=='link':g['link_reset_clean']=False
   if case=='bank':g['source_bank']=1
   with self.subTest(case=case),self.assertRaises(ValueError):grade(self.p,**g)
if __name__=='__main__':unittest.main()
