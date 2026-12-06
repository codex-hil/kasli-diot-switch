import json,unittest
from functools import reduce
from operator import xor
import test_kd09_single_executor as fixture
from kd09_sustained_contract import plan,admit,NATIVE_SHA
from kd09_single_executor import execute
from kd09_generator_evidence import normalize
PROFILE='kd09-single-512b-100k-80k'
class Backend(fixture.Backend):
 def capture_packet(self,label):
  r=super().capture_packet(label)
  if label!='final':return r
  b=bytearray(r);at=34+72*2;b[at:at+8]=(int.from_bytes(b[at:at+8],'little')+80000).to_bytes(8,'little');b[-1]=reduce(xor,b[:-1],0);return bytes(b)
 def generate(self,p,a):
  self.calls.append('generate');self.time=1250000001
  return dict(count=100000,size=512,requested_pps=80000,started_ns=1,ended_ns=self.time,sent=100000)
 def receive_results(self):
  lines,rc=super().receive_results();s=json.loads(lines[0]);s.update(expected=100000,unique=100000);f=json.loads(lines[1]);f.update(packets=100000,bytes=512*100000-(1 if self.fault=='shortbytes' else 0));return [json.dumps(s),json.dumps(f)],rc
class Short(unittest.TestCase):
 def test_closed_tuple_and_budget(self):
  p=plan(PROFILE,reviewed_1s=True);self.assertEqual((p['count'],p['size'],p['requested_pps'],p['nominal_offered_ns'],p['native_receive_ms']),(100000,512,80000,1250000000,20000))
  args=dict(now_ns=1,deadline_ns=8550000001,owned=42,observed_owner=42,baseline_settled=True,queue=1,native_sha256=NATIVE_SHA);admit(p,**args)
  with self.assertRaises(ValueError):admit(p,**dict(args,deadline_ns=8550000000))
  p['size']=1514
  with self.assertRaises(ValueError):admit(p,**args)
 def test_real_executor_synthetic_short_sequence(self):self.assertEqual(execute(plan(PROFILE,reviewed_1s=True),Backend())['count'],100000)
 def test_bytes_sequence_deadline_and_native_failure(self):
  for f in ('shortbytes','duplicate','crash','late','reset','foreign'):
   with self.subTest(f=f),self.assertRaises((ValueError,RuntimeError)):execute(plan(PROFILE,reviewed_1s=True),Backend(f))
 def test_short_kernel_record_and_wrong_size(self):
  p=plan(PROFILE,reviewed_1s=True);r=dict(status='CALIBRATION_CAPTURED_NOT_FORWARDING_SIGNOFF',cleanup='owned pktgen module unloaded',mode='single',source='enp23s0',destination='enp21s0',pairs=[['enp23s0','enp21s0']],count=100000,size_without_fcs=512,requested_pps=80000,generator_result='Result: OK: 1250000(c250000+d1000000) usec, 100000 (512byte,0frags)\nerrors: 0\n')
  self.assertEqual(normalize(p,r,command_started_ns=1,command_ended_ns=1500000001)['size'],512)
  r['generator_result']=r['generator_result'].replace('512byte','1514byte')
  with self.assertRaises(ValueError):normalize(p,r,command_started_ns=1,command_ended_ns=1500000001)
if __name__=='__main__':unittest.main()
