import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from kd09_five_second import review_first_stage,FiveBackend,FiveStage
from kd09_sustained_contract import plan,admit,NATIVE_SHA
from test_kd09_single_executor import Backend,raw
from kd09_single_executor import execute
from functools import reduce
from operator import xor
ROOT=Path(__file__).resolve().parents[1];FIRST=ROOT/'evidence/kd09-quiesced-hardware-v1-2026-10-27'
class HighRate(unittest.TestCase):
 def test_pinned_review(self):self.assertEqual(review_first_stage(FIRST)['status'],'PINNED_FIRST_STAGE_REVIEWED')
 def test_changed_review_rejected(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t);(p/'audit.json').write_text('{}')
   with self.assertRaises(ValueError):review_first_stage(p)
 def test_deadline(self):
  p=plan('kd09-single-80k-100k',reviewed_1s=True);a=dict(now_ns=1,deadline_ns=8_550_000_001,owned=42,observed_owner=42,baseline_settled=True,queue=1,native_sha256=NATIVE_SHA);admit(p,**a);a['deadline_ns']-=1
  with self.assertRaises(ValueError):admit(p,**a)
 def test_constructor_closed_before_io(self):
  with self.assertRaises(ValueError):FiveBackend(plan('kd09-single-1s-20k'),'/missing','/missing',0,'/missing',FIRST)
 def test_executor100k80k(self):
  b=Backend();capture=b.capture_packet
  def packet(label):
   a=capture(label)
   if label!='final':return a
   x=bytearray(a);at=34+72*2;x[at:at+8]=(int.from_bytes(x[at:at+8],'little')+80000).to_bytes(8,'little');x[-1]=reduce(xor,x[:-1],0);return bytes(x)
  b.capture_packet=packet
  def generate(p,a):b.time=1_250_000_001;return dict(count=100000,size=1514,requested_pps=80000,started_ns=1,ended_ns=b.time,sent=100000)
  b.generate=generate;old=b.receive_results
  def results():
   lines,rc=old();s=json.loads(lines[0]);s.update(expected=100000,unique=100000);f=json.loads(lines[1]);f.update(packets=100000,bytes=1514*100000);return [json.dumps(s),json.dumps(f)],rc
  b.receive_results=results;r=execute(plan('kd09-single-80k-100k',reviewed_1s=True),b);self.assertEqual(r['count'],100000);self.assertEqual(r['unattributed_ingress'],0)
if __name__=='__main__':unittest.main()
