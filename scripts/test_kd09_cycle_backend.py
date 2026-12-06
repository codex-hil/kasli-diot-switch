"""Full callback composition; synthetic I/O/transport, raw validator separately tested."""
import json,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from kd09_cycle_backend import Backend
from afxdp_sustained_plan import SUSTAINED_PAIRS
import test_kd09_cycle_accounting as fixture
ROOT=Path(__file__).resolve().parents[1]
class IO:
 lease=0;scripts=ROOT/'scripts'
 def __init__(self,fault=None):self.t=1;self.fault=fault;self.transport=None;self.calls=[]
 def now(self):return self.t
 def cancelled(self):return False
 def assert_lease(self):self.calls.append('lease')
 def policy(self):self.calls.append('policy')
 def inspect(self,dst):
  t=self.transport;active=dst in t.transcripts and dst not in t.closed
  return dict(ifindex=5+list(d for _,d in SUSTAINED_PAIRS).index(dst),prog_id=t.owner[dst] if active else 0,drv_prog_id=t.owner[dst] if active else 0,skb_prog_id=0,hw_prog_id=0)
 def capture(self,label,budget,owners):
  self.calls.append(label)
  if label=='final':self.t=40_000_000_000
  return dict(raw_hex='00',nic={})
 def tool(self,argv,timeout):
  self.calls.append('generate');self.argv=argv;self.t=11_000_000_001;Path(argv[-1]).write_text(json.dumps(fixture.Accounting().record()))
 def verify_cleanup(self):return True
class Transport:
 def __init__(self,io):self.io=io;io.transport=self;self.transcripts={};self.owner={};self.lines={};self.closed=[];self.acks=[]
 def start(self,dst,argv,lease,index,deadline):
  self.owner[dst]=41+len(self.owner);self.transcripts[dst]=SimpleNamespace(ifindex=index);self.lines[dst]=[]
  if self.io.fault=='partial' and len(self.owner)==2:raise RuntimeError('partial startup')
  return dict(owned=self.owner[dst],deadline_ns=35_000_000_000)
 def finished(self,dst):self.io.t=35_000_000_000
 def ack(self,dst,owner,now):self.acks.append(dst);self.closed.append(dst)
 def result(self,dst,deadline):return dict(expected=800000,unique=800000,missing=0,duplicates=0,reordered=0,invalid_sequence=0,wrong_source=0,malformed_frames=0)
 def cancel_attempt(self,dst):self.closed.append(dst);return self.io.fault!='cleanup'
class Composition(unittest.TestCase):
 def case(self,fault=None):
  with tempfile.TemporaryDirectory() as t:
   io=IO(fault);transport=Transport(io);proof=dict(sources={s:dict(queue=1,source_bank=i) for i,(s,_) in enumerate(SUSTAINED_PAIRS)})
   with patch('kd09_cycle_backend.proof_review',return_value=proof),patch('kd09_cycle_backend.recheck',return_value=True),patch('kd09_cycle_backend.observations',return_value=dict(accounting=dict(rx_delta=[800000]*3,tx_delta=[0]*3,bank_map={s:i for i,(s,_) in enumerate(SUSTAINED_PAIRS)},link_reset_clean=True))):
    b=Backend(io,ROOT/'evidence/kd09-long-deployment-v1-2026-10-27/deploy/afxdp_rx_probe',Path(t)/'stage',{},transport=transport);r=b.run()
   self.assertTrue((b.directory/'cycle-result.json').exists());return io,transport,r
 def test_whole_wiring_and_explicit_generator(self):
  io,t,r=self.case();self.assertEqual(r['status'],'PASS_OFFLINE_CYCLE_LIFECYCLE_ACCOUNTING');self.assertEqual(len(t.acks),3);self.assertIn('max-80k-10s',io.argv);self.assertLess(io.calls.index('baseline'),io.calls.index('generate'))
 def test_partial_start_prevents_generation(self):
  io,t,r=self.case('partial');self.assertNotIn('generate',io.calls);self.assertEqual(len(t.closed),2);self.assertFalse(r['status'].startswith('PASS'))
 def test_unknown_cleanup_retains_and_saves(self):self.assertTrue(self.case('cleanup')[2]['retain_leases'])
if __name__=='__main__':unittest.main()
