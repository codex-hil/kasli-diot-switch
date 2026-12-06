"""Real long backend wiring, synthetic station/native/raw callbacks, no HW."""
import tempfile,unittest,json
from pathlib import Path
from unittest.mock import patch
import kd09_contention_long_backend as live
import test_kd09_contention_backend as short
from kd09_contention_long_executor import execute
from kd09_contention_long_replay_fixture import generator
from kd09_contention_long_contract import SOURCES,FIELDS
class IO(short.IO):
 def tool(self,argv,timeout_ns):self.time+=10500000000;Path(argv[-1]).write_text(json.dumps(generator()))
class Native(short.Native):
 def start(self,argv,fd,end):
  assert argv[1:8]==['--execute-contention-long-v1','enp21s0','1','35000','800000','800000','1514']
  self.io.active=True;self.end=self.io.time+35000000000
  return dict(owned=42,deadline_ns=self.end)
 def results(self):
  row=dict.fromkeys(FIELDS,0);row.update(expected=800000,unique=440000,missing=360000)
  return {s:dict(row) for s in SOURCES}
class BackendWiring(unittest.TestCase):
 def test_long_components_composition(self):
  binary=Path(__file__).resolve().parents[1]/'evidence/kd09-contention-long-native-v1-2026-11-04/afxdp_rx_contention_long'
  with tempfile.TemporaryDirectory() as d:
   io=IO(d);proof=dict(sources={s:dict(queue=1) for s in SOURCES})
   def probes(*args,**kwargs):
    frames=['00c08801f640'+m+'88b5'+'00'*46 for m in ('00c08801f642','00c08801f644')];start=io.time;io.time+=500000000
    return dict(started_ns=start,ended_ns=io.time,cases=[dict(source=s,sent_hex=f,received_hex=[f]) for s,f in zip(SOURCES,frames)])
   with patch.object(live,'Transport',lambda:Native(io)),patch.object(live,'proofs_validate',return_value=proof),patch.object(live,'recheck',return_value=True),patch.object(live,'qualify',return_value=dict(status='WHOLE_PRELOAD_KD09_WINDOW_STABLE')),patch.object(live,'interval',return_value=dict(rx_delta=[0,800000,800000],tx_delta=[720000,0,0],link_reset_clean=True)),patch.object(live,'recovery',return_value=dict(status='synthetic')),patch.object(live,'probe',probes):
    b=live.Backend(io,binary,{},Path(d)/'trial');r=execute(b)
   self.assertTrue(r['status'].startswith('PASS_'));self.assertEqual(r['accounting']['missing'],720000);self.assertFalse(io.active)
 def test_wrong_binary(self):
  with tempfile.TemporaryDirectory() as d:
   f=Path(d)/'bad';f.write_bytes(b'wrong');io=IO(d);b=live.Backend(io,f,{},Path(d)/'trial');r=execute(b)
   self.assertFalse(r['status'].startswith('PASS_'));self.assertFalse(io.active)
if __name__=='__main__':unittest.main()
