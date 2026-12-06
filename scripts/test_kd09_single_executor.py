"""Coupled executor with synthetic raw UART and mocked native/process I/O."""
import json,unittest
from pathlib import Path
from functools import reduce
from operator import xor
from kd09_single_executor import execute
from kd09_sustained_contract import plan,NATIVE_SHA
from afxdp_fanin_live import raw_window
from afxdp_fanin_executor import CleanupUnknown
root=Path(__file__).resolve().parents[1]
anchor=raw_window(json.loads((root/'evidence/kd09-pressure-hardware-v1-2026-10-26/results/overload/final-attempt-0-kd9.json').read_text()),9)[-1]
def raw(final,fault):
 b=bytearray(anchor)
 def add(at,width,n):b[at:at+width]=(int.from_bytes(b[at:at+width],'little')+n).to_bytes(width,'little')
 if final:
  b[3]=(b[3]+1)%256
  for at in range(6,34,4):add(at,4,1)
  add(34+72*2,8,20000)
  for p in range(3):add(1058+104*p+4,4,1);add(410+64*p,8,1000)
  if fault=='reset':add(458,8,1)
  if fault=='counter':b[34+72*2:42+72*2]=bytes(8)
 b[-1]=reduce(xor,b[:-1],0);return bytes(b)
class Backend:
 def __init__(self,fault=None):self.fault=fault;self.time=1;self.calls=[]
 def assert_lease(self):return self.fault!='lease'
 def assert_static(self):pass
 def capture_packet(self,label):self.calls.append(label);return raw(label=='final',self.fault)
 def queue_proof(self,p):return dict(queue=1,ifindex=5,source_bank=2)
 def start_receiver(self,p,proof):
  self.calls.append('start')
  if self.fault=='launch':raise RuntimeError('partial launch')
  return ['OWNERSHIP_CANDIDATE 42 5','RX_DEADLINE_NS 20000000000','READY_ZERO_COPY']
 def now(self):return self.time
 def owner(self):return 99 if self.fault=='foreign' else 42
 def native_sha256(self):return NATIVE_SHA
 def generate(self,p,a):
  self.calls.append('generate');self.time=1_000_000_001
  if self.fault in ('generator','cancel','cancel_exception'):raise RuntimeError('generator crash')
  return dict(count=20000,size=1514,requested_pps=20000,started_ns=1,ended_ns=1000 if self.fault=='burst' else self.time,sent=20000)
 def wait_finished(self):self.time=30_000_000_000 if self.fault=='late' else 20_000_000_000;return 'RX_FINISHED_ATTACHED'
 def write_private_ack(self,owner):self.calls.append('ack');assert owner==42
 def receive_results(self):
  s=dict(sequence_status='PASS_SEQUENCES',expected=20000,unique=20000,missing=0,duplicates=1 if self.fault=='duplicate' else 0,reordered=0,invalid_sequence=0,foreign=0,wrong_source=0,malformed_frames=0)
  f=dict(status='PASS_RX_PROBE',stage='pre_detach_snapshot',zero_copy=True,statistics_valid=True,cleanup_ok=True,packets=20000,bytes=20000*1514,malformed=0,rx_dropped=0,rx_invalid_descs=0,rx_ring_full=0)
  return [json.dumps(s),json.dumps(f)],1 if self.fault=='crash' else 0
 def cleanup_owned(self):self.calls.append('cleanup');return self.fault!='cleanup'
 def cancel_owned(self):
  self.calls.append('cancel')
  if self.fault=='cancel_exception':raise OSError('unknown child')
  return self.fault not in ('cleanup','cancel')
 def save(self,name,value):
  self.calls.append('receipt' if name=='single-execution.json' else 'save')
  if name=='single-execution.json':self.receipt=value
class Coupled(unittest.TestCase):
 def test_success(self):
  b=Backend();r=execute(plan('kd09-single-1s-20k'),b);self.assertEqual(r['count'],20000);self.assertLess(b.calls.index('final'),b.calls.index('ack'));self.assertEqual(b.calls[-3:],['cleanup','save','receipt'])
 def test_failures(self):
  for fault in ('lease','launch','foreign','generator','burst','late','counter','reset','duplicate','crash','cleanup','cancel','cancel_exception'):
   b=Backend(fault)
   with self.subTest(fault=fault),self.assertRaises((ValueError,RuntimeError)):execute(plan('kd09-single-1s-20k'),b)
   self.assertNotIn('save',b.calls)
   if fault in ('cleanup','cancel','cancel_exception'):
    with self.assertRaises(CleanupUnknown):execute(plan('kd09-single-1s-20k'),Backend(fault))
if __name__=='__main__':unittest.main()
