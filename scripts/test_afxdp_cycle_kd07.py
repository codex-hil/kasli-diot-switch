#!/usr/bin/env python3
import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from run_afxdp_cycle import PAIRS,BANKS,CycleOps,SustainedOps,verify_kd07_cycle_proofs
from afxdp_fanin_live import SINGLE_PIN
from afxdp_group_executor import review_kd07_group
ROOT=Path(__file__).resolve().parents[1]
class KD07Cycle(unittest.TestCase):
 def test_directional_proofs(self):
  dirs={p:Path('/proof')/p[0] for p in PAIRS};queues=dict.fromkeys(BANKS,1)
  with patch('afxdp_fanin_live.source_proof',return_value=1) as proof:
   self.assertEqual(len(verify_kd07_cycle_proofs(dirs,SINGLE_PIN,queues)),3)
   self.assertEqual([c.args[1:] for c in proof.call_args_list],[(s,d,7) for s,d in PAIRS])
  for bad in ('pin','missing','queue','failure'):
   with self.subTest(fault=bad),patch('afxdp_fanin_live.source_proof',side_effect=ValueError('expired') if bad=='failure' else None,return_value=2 if bad=='queue' else 1),self.assertRaises(ValueError):
    verify_kd07_cycle_proofs({} if bad=='missing' else dirs,'bad' if bad=='pin' else SINGLE_PIN,queues)
 def test_explicit_adapter(self):
  with tempfile.TemporaryDirectory() as d:
   for cls in (CycleOps,SustainedOps):
    ops=cls('/fake',d,0,lambda:False,fpga_version=7,queue_map=dict.fromkeys(BANKS,1))
    self.assertEqual(ops.fpga_version,7)
    for s,t in PAIRS:
     c,_,_=ops.command(s,t,ops.values);self.assertEqual(c[3],'1');self.assertEqual(c[4],'35000' if cls is SustainedOps else '20000')
    for v in (5,6,True,8):
     with self.assertRaises(ValueError):cls('/fake',d,0,lambda:False,fpga_version=v)
 def test_executor_kd07_gate_before_ack_and_cleanup(self):
  from test_afxdp_group_executor import Lifecycle
  for reject in (False,True):
   with self.subTest(reject=reject),patch('afxdp_group_executor.review_kd07_group',side_effect=ValueError('interval invalid') if reject else None,return_value={'checked':True}) as gate,patch('afxdp_group_executor.review',return_value={'mock_review':True}):
    result,events=Lifecycle().case(pairs=PAIRS,kd07=True)
    self.assertEqual(gate.call_count,1)
    self.assertIn(('close','all'),events)
    self.assertEqual(('ack','all') in events,not reject)
    self.assertEqual(result['status']=='PASS_GROUP_RX_TRIAL',not reject)
    self.assertEqual(result['cleanup_errors'],[])
 def test_actual_raw_diagnostics_and_before_ack_rejection(self):
  r=json.loads((ROOT/'evidence/kd07-max80k-source25-v1-2026-10-24/results/max-80k/receiver.json').read_text())['stable_snapshots'];a=r['before']['fpga'];b=r['after']['fpga'];saved=[]
  class Ops:
   def save(self,name,data):saved.append((name,data))
  diagnostic=review_kd07_group(Ops(),a,b)
  self.assertEqual(diagnostic['tx_progress'][0]['counter_deltas']['accepted_byte_cycles'],80000*1526)
  self.assertEqual(saved[-1][0],'kd07-diagnostics-delta.json')
  # Exact decoded/raw input, then injected interval rejection: evidence must be saved first.
  saved.clear()
  with patch('afxdp_trial_checks.fpga_counters',side_effect=ValueError('link event')),self.assertRaises(ValueError):review_kd07_group(Ops(),a,b)
  self.assertEqual(len(saved),1)
  with self.assertRaises(ValueError):review_kd07_group(Ops(),b,a)
if __name__=='__main__':unittest.main(verbosity=2)
