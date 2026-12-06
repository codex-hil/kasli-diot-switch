import json,unittest
from functools import reduce
from operator import xor
import test_kd09_single_executor as fixture
from kd09_sustained_contract import plan,admit,NATIVE_SHA
from kd09_generator_evidence import normalize
from kd09_single_executor import execute
PROFILE='kd09-single-800k-80k-10s'
class Backend(fixture.Backend):
 def start_receiver(self,p,proof):return [x.replace('20000000000','35000000000') for x in super().start_receiver(p,proof)]
 def capture_packet(self,label):
  raw=super().capture_packet(label)
  if label!='final':return raw
  b=bytearray(raw);at=34+72*2;b[at:at+8]=(int.from_bytes(b[at:at+8],'little')+780000).to_bytes(8,'little');b[-1]=reduce(xor,b[:-1],0);return bytes(b)
 def generate(self,p,a):
  self.calls.append('generate');self.time=10_000_000_001
  return dict(count=800000,size=1514,requested_pps=80000,started_ns=1,ended_ns=self.time,sent=800000)
 def wait_finished(self):self.time=44_000_000_001 if self.fault=='late' else 35_000_000_000;return 'RX_FINISHED_ATTACHED'
 def receive_results(self):
  lines,rc=super().receive_results();s=json.loads(lines[0]);s.update(expected=800000,unique=800000);f=json.loads(lines[1]);f.update(packets=800000,bytes=1514*800000);return [json.dumps(s),json.dumps(f)],rc
class Contract(unittest.TestCase):
 def test_exact_receive_and_budget(self):
  p=plan(PROFILE,reviewed_1s=True);self.assertEqual((p['count'],p['native_receive_ms'],p['native_ack_ms'],p['software_ack_guard_ns']),(800000,35000,10000,9000000000))
  args=dict(now_ns=1,deadline_ns=17300000001,owned=42,observed_owner=42,baseline_settled=True,queue=1,native_sha256=NATIVE_SHA)
  a=admit(p,**args);self.assertEqual(a['generator_timeout_ns'],12000000000)
  with self.assertRaises(ValueError):admit(p,**dict(args,deadline_ns=17300000000))
 def test_real_executor_synthetic800k(self):
  b=Backend();r=execute(plan(PROFILE,reviewed_1s=True),b);self.assertEqual(r['count'],800000);self.assertEqual(r['unattributed_ingress'],0);self.assertEqual(b.receipt['ack_ns'],35000000000)
 def test_late_ack_and_sequence_loss_rejected(self):
  for fault in ('late','duplicate','crash','reset','foreign'):
   with self.subTest(fault=fault),self.assertRaises((ValueError,RuntimeError)):execute(plan(PROFILE,reviewed_1s=True),Backend(fault))
 def test_kernel_runtime_not_command_overhead(self):
  p=plan(PROFILE,reviewed_1s=True)
  r=dict(status='CALIBRATION_CAPTURED_NOT_FORWARDING_SIGNOFF',cleanup='owned pktgen module unloaded',mode='single',source=p['source'],destination=p['destination'],count=800000,size_without_fcs=1514,requested_pps=80000,pairs=[[p['source'],p['destination']]],generator_result='Result: OK: 10000000(c2500000+d7500000) usec, 800000 (1514byte,0frags)\nerrors: 0\n')
  self.assertEqual(normalize(p,r,command_started_ns=1,command_ended_ns=11000000001)['ended_ns'],10000000000)
  for text in ('1000(c250+d750)','13000000(c2500000+d10500000)'):
   with self.assertRaises(ValueError):normalize(p,dict(r,generator_result=r['generator_result'].replace('10000000(c2500000+d7500000)',text)),command_started_ns=1,command_ended_ns=11000000001)
if __name__=='__main__':unittest.main()
