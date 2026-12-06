import copy,unittest
from unittest.mock import patch
import kd11_native_traffic as native
from kd11_protocol import COUNTERS
from kd11_lane_time import duration_ns
class Native(unittest.TestCase):
 def inputs(self,c):
  count=c['count'];stats=dict(status='PASS_BOUNDED_NATIVE_CAPTURE',records=c['expected'],capped=False,cancelled=False,started_ns=10,finished_ns=6000000011,ports=[dict(nic=n,received=7*count,kernel_packets=7*count,kernel_drops=0,socket_rcvbuf=16777216) for n in native.NICS]);ready=dict(status='NATIVE_SOCKETS_READY',started_ns=10,end_ns=6000000010)
  account=dict(status='PASS_EXACT_STREAM',records=c['expected'],missing=0,invalid=0,duplicates=0,reordered=0,unexpected=0,truncated=0,unique=[[count]*7+[0]]*3)
  final=dict(analyzer_complete=True,analyzer_armed=False,analyzer_busy=False,run=c['run'],counters={k:(7*count if k in ('total','good') else 0) for k in COUNTERS},source_good=[count]*7+[0]*4,source_last=[count]*7+[0]*4)
  gens={i:dict(sent=count,generator_rejected=0,commands_rejected=0,generator_busy=False) for i in range(7)};busy={i:dict(generator_busy=True,sent=1,generator_rejected=0) for i in range(7)}
  return [stats,account,final,gens,busy,10000000,ready]
 def test_valid_both_profiles_and_bounds(self):
  for c in native.CASES:
   self.assertTrue(native.assess_native(c,*self.inputs(c)));self.assertLess(duration_ns(c['count'],c['period'],6)/1e9+.1,6);self.assertLess(c['count']*c['period'],2000000000)
 def test_failures_refused(self):
  c=native.CASES[0]
  for fault in ('kernel-drop','kernel-count','buffer','records','deadline','account-missing','account-bytes','account-duplicate','account-source','foreign','generator-count','no-busy','already-finished','late-launch'):
   x=copy.deepcopy(self.inputs(c))
   if fault=='kernel-drop':x[0]['ports'][0]['kernel_drops']=1
   elif fault=='kernel-count':x[0]['ports'][0]['kernel_packets']-=1
   elif fault=='buffer':x[0]['ports'][0]['socket_rcvbuf']=1024
   elif fault=='records':x[0]['records']-=1
   elif fault=='deadline':x[0]['finished_ns']=100
   elif fault=='account-missing':x[1]['missing']=1
   elif fault=='account-bytes':x[1]['invalid']=1
   elif fault=='account-duplicate':x[1]['duplicates']=1
   elif fault=='account-source':x[1]['unique'][0][0]-=1
   elif fault=='foreign':x[2]['counters']['foreign']=1
   elif fault=='generator-count':x[3][0]['sent']-=1
   elif fault=='no-busy':x[4][0]['generator_busy']=False
   elif fault=='already-finished':x[4][0]['sent']=c['count']
   elif fault=='late-launch':x[5]=250000001
   with self.subTest(fault=fault),self.assertRaises(ValueError):native.assess_native(c,*x)
 def test_child_unknown_cleanup_is_explicit(self):
  class Child:
   pid=999999
   def poll(self):return None
   def wait(self,timeout):raise OSError('reap failed')
  native.CHILD_CLEANUP_UNKNOWN=False
  with patch.object(native.os,'killpg',return_value=None),self.assertRaises(RuntimeError):native.stop_child(Child())
  self.assertTrue(native.CHILD_CLEANUP_UNKNOWN);native.CHILD_CLEANUP_UNKNOWN=False
if __name__=='__main__':unittest.main()
