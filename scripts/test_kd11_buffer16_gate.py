import copy,itertools,unittest
from kd11_buffer16_gate import validate,STATUS
class Gate(unittest.TestCase):
 def fixture(self):return dict(status=STATUS,hardware_access=False,cases=[dict(kbytes=k,step_ns=s,port=p,offered=7,received=3 if k==4 and not s else 7,overflow=4 if k==4 and not s else 0) for k,s,p in itertools.product((4,16),(0,30000),(7,8,9,10))])
 def test_valid(self):self.assertTrue(validate(self.fixture()))
 def test_incomplete_or_wrong_controls_refused(self):
  for fault in ('missing','duplicate','wrongstatus','control','conservation','no-mechanism','hardware'):
   x=copy.deepcopy(self.fixture())
   if fault=='missing':x['cases'].pop()
   elif fault=='duplicate':x['cases'][-1]=x['cases'][0]
   elif fault=='wrongstatus':x['status']='PASS_FIFO_ONLY'
   elif fault=='control':x['cases'][-1].update(received=6,overflow=1)
   elif fault=='conservation':x['cases'][0]['received']=2
   elif fault=='no-mechanism':x['cases'][0].update(received=7,overflow=0)
   else:x['hardware_access']=True
   with self.subTest(fault=fault),self.assertRaises(ValueError):validate(x)
if __name__=='__main__':unittest.main()
