#!/usr/bin/env python3
"""Replay retained mixed-link windows; synthetic future readiness is not HW proof."""
import copy,json,tempfile,unittest
from pathlib import Path
from afxdp_group_barrier import Barrier
from afxdp_group_snapshot import acquire_phase,validate_group_fpga,GroupLinkNotReady
from run_afxdp_cycle import PAIRS
ROOT=Path(__file__).resolve().parents[1]
class Settling(unittest.TestCase):
 def case(self,*,duration=20,windows=4,fault=None,pairs=PAIRS,reserve=4):
  recorded=ROOT/'evidence/afxdp-cycle-50k-hardware-2026-10-22/max-50k'
  captures=[json.loads((recorded/(n+'-fpga.json')).read_text()) for n in ('baseline','baseline-window1','baseline-window2')]
  synthetic=copy.deepcopy(captures[-1])
  for packet in synthetic['packets']:packet['link_mask']=7
  captures.append(synthetic)
  clock=[0];calls=[];b=Barrier(pairs)
  for _,n in pairs:self.assertTrue(b.receiver_ready(n,duration*1_000_000_000,0))
  def capture(*args,**kwargs):
   label=args[4];deadline=args[6];index=len(calls);calls.append(label)
   clock[0]+=3_120_000_000
   if clock[0]>=deadline:raise RuntimeError('Capture exceeded actual deadline')
   data=copy.deepcopy(captures[index])
   if fault=='invalid' and index==0:data['packets'][0]['error']=1
   if fault=='never-ready' and index==3:data['packets'][0]['link_mask']=6
   validate_group_fpga(data)
   return dict(status='CAPTURED_GROUP_ATTACHED_NOT_CONSERVATION_SIGNOFF',nic={n:{} for _,n in pairs})
  with tempfile.TemporaryDirectory() as d:
   def run():return acquire_phase(b,None,0,d,'baseline',lambda:{n:True for _,n in pairs},now=lambda:clock[0],capture_fn=capture,baseline_windows=windows,baseline_reserve_s=reserve)
   success=duration*1_000_000_000-4*3_120_000_000>=reserve*1_000_000_000 and reserve in (4,13) and windows==4 and fault is None and len(pairs)==3
   if success:
    r=run();self.assertEqual(b.state,'GENERATING');self.assertEqual(len(r['readiness_windows']),4)
    self.assertGreaterEqual(min(b.ends.values())-clock[0],reserve*1_000_000_000)
   else:
    with self.assertRaises((RuntimeError,ValueError)):run()
    self.assertEqual(b.state,'ABORT')
   self.assertFalse(b.acks)
  return calls
 def test_actual_three_windows_remain_rejected(self):
  self.assertEqual(len(self.case(duration=15,windows=3)),3)
  self.assertEqual(len(self.case(duration=15,windows=4)),3)
 def test_fourth_fresh_window_requires_bounded_room(self):
  self.assertEqual(len(self.case()),4)
  self.assertEqual(len(self.case(fault='never-ready')),4)
 def test_sustained_reserve(self):
  self.assertEqual(len(self.case(duration=35,reserve=13)),4)
  self.assertEqual(len(self.case(duration=20,reserve=13)),2)
  self.assertEqual(len(self.case(duration=35,reserve=12)),0)
 def test_invalid_not_retried_and_duplex_unchanged(self):
  self.assertEqual(len(self.case(fault='invalid')),1)
  self.assertEqual(len(self.case(pairs=(('enp21s0','enp23s0'),('enp23s0','enp21s0')))),0)
  for windows in (True,0,5):self.assertEqual(len(self.case(windows=windows)),0)
if __name__=='__main__':unittest.main(verbosity=2)
