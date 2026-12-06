#!/usr/bin/env python3
import unittest
from run_afxdp_cycle import CycleOps,SustainedOps,PAIRS,queue_map_checked
from afxdp_traffic_admission import admit
class Queues(unittest.TestCase):
 def test_per_destination_queue_and_legacy_default(self):
  mapping={'enp21s0':1,'enp23s0':0,'enp25s0':3}
  ops=CycleOps('/fake','/tmp',0,lambda:False,queue_map=mapping)
  legacy=CycleOps('/fake','/tmp',0,lambda:False)
  for src,dst in PAIRS:
   self.assertEqual(ops.command(src,dst,ops.values)[0][3],str(mapping[dst]))
   self.assertEqual(legacy.command(src,dst,legacy.values)[0][3],'2')
 def test_invalid_maps_and_sustained_contract(self):
  good={'enp21s0':1,'enp23s0':0,'enp25s0':3}
  for bad in ({},dict(good,enp0s31f6=1),dict(good,enp21s0=True),dict(good,enp21s0=4)):
   with self.assertRaises(ValueError):queue_map_checked(bad)
  with self.assertRaises(ValueError):SustainedOps('/fake','/tmp',0,lambda:False,queue_map=good)
  admitted=SustainedOps('/fake','/tmp',0,lambda:False,queue_map={n:1 for n in good})
  for src,dst in PAIRS:self.assertEqual(admitted.command(src,dst,admitted.values)[0][3],'1')
 def test_matching_readiness_queue_required(self):
  n=dict(status='READY_FOR_BOUNDED_TRAFFIC',interface='enp21s0',queue=1,source_mac='00:11:22:33:44:55',expected=1000,size=60,monotonic_ns=1000000000,receive_deadline_ns=6000000000)
  kw=dict(dst='enp21s0',source_mac=n['source_mac'],count=1000,size=60,now_ns=1100000000)
  self.assertTrue(admit(n,queue=1,**kw))
  with self.assertRaises(ValueError):admit(n,queue=2,**kw)
if __name__=='__main__':unittest.main(verbosity=2)
