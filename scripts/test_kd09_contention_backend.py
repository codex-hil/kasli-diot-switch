"""Backend composition with synthetic station/native/raw callbacks; no HW."""
import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import kd09_contention_backend as live
from kd09_contention_executor import execute
from kd09_contention_contract import SOURCES,FIELDS
import test_kd09_contention_generator as generator_fixture
from kd09_contention_observation import NICS

class IO:
 def __init__(self,d):self.scripts=Path(d);self.lease=0;self.time=1000000000;self.cancelled=lambda:False;self.active=False
 def now(self):return self.time
 def assert_lease(self):return True
 def policy(self):pass
 def inspect(self,n,timeout_ns=1):
  owner=42 if self.active and n=='enp21s0' else 0
  return dict(ifindex=NICS[n],prog_id=owner,drv_prog_id=owner,skb_prog_id=0,hw_prog_id=0)
 def capture_contention(self,label,deadline,owner):
  start=self.time;self.time+=3000000000
  stats=dict(rx_errors=0,rx_missed_errors=0,tx_errors=0)
  return dict(capture={},nic={n:dict(ifindex=i,owned=owner if n=='enp21s0' else 0,monotonic_ns=self.time,stats=dict(stats)) for n,i in NICS.items()},started_ns=start,ended_ns=self.time,deadline_ns=deadline)
 def tool(self,argv,timeout_ns):
  import json
  self.time+=1500000000;Path(argv[-1]).write_text(json.dumps(generator_fixture.Generator().fixture()))
 def verify_cleanup(self):return not self.active
class Native:
 def __init__(self,io):self.io=io;self.lines=[];self.returncode=0;self.ack_ns=None;self.eof_observed=True
 def start(self,argv,fd,end):
  assert argv[1:8]==['--execute-contention-v1','enp21s0','1','20000','100000','100000','1514']
  self.io.active=True;self.end=self.io.time+20000000000
  return dict(owned=42,deadline_ns=self.end)
 def finished(self):self.io.time=self.end;return dict(owned=42,deadline_ns=self.end,finished_attached=True)
 def ack(self,owner,end):self.ack_ns=self.io.time;self.io.active=False
 def results(self):
  row=dict.fromkeys(FIELDS,0);row.update(expected=100000,unique=55000,missing=45000)
  return {s:dict(row) for s in SOURCES}
 def cancel(self):self.io.active=False;return True
class Wiring(unittest.TestCase):
 def test_composition_and_frozen_native(self):
  binary=Path(__file__).resolve().parents[1]/'evidence/kd09-contention-native-v1-2026-10-31/afxdp_rx_contention'
  with tempfile.TemporaryDirectory() as d:
   io=IO(d)
   proof=dict(sources={s:dict(queue=1) for s in SOURCES})
   def probes(*a,**kw):
    frames=['00c08801f640'+m+'88b5'+'00'*46 for m in ('00c08801f642','00c08801f644')]
    start=io.time;io.time+=500000000
    return dict(started_ns=start,ended_ns=io.time,cases=[dict(source=s,sent_hex=f,received_hex=[f]) for s,f in zip(SOURCES,frames)])
   with patch.object(live,'Transport',lambda:Native(io)),patch.object(live,'proofs_validate',return_value=proof),patch.object(live,'recheck',return_value=True),patch.object(live,'qualify',return_value=dict(status='WHOLE_PRELOAD_KD09_WINDOW_STABLE')),patch.object(live,'interval',return_value=dict(rx_delta=[0,100000,100000],tx_delta=[90000,0,0],link_reset_clean=True)),patch.object(live,'recovery',return_value=dict(status='synthetic')),patch.object(live,'probe',probes):
    b=live.Backend(io,binary,{},Path(d)/'trial');r=execute(b)
   self.assertEqual(r['status'],'PASS_OFFLINE_CONTENTION_LIFECYCLE_NOT_HW_SIGNOFF')
   self.assertTrue((Path(d)/'trial/native-transcript.json').exists());self.assertFalse(io.active)
 def test_wrong_native_refuses_before_attach(self):
  with tempfile.TemporaryDirectory() as d:
   binary=Path(d)/'foreign';binary.write_bytes(b'foreign');io=IO(d)
   b=live.Backend(io,binary,{},Path(d)/'trial');r=execute(b)
   self.assertEqual(r['status'],'FAIL_CONTENTION');self.assertFalse(io.active)
if __name__=='__main__':unittest.main()
