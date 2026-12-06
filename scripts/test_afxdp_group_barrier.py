#!/usr/bin/env python3
import unittest
from afxdp_group_barrier import Barrier
PAIRS=[('enp23s0','enp21s0'),('enp21s0','enp23s0')]
class Group(unittest.TestCase):
 def prepared(self,pairs=PAIRS,finish_generator=True):
  b=Barrier(pairs)
  for _,dst in pairs:self.assertTrue(b.receiver_ready(dst,15_000_000_000,0))
  self.assertTrue(b.baseline_complete(4_000_000_000,True,True))
  if finish_generator:self.assertTrue(b.generator_complete(5_000_000_000,True))
  return b
 def test_duplex_and_cycle(self):
  for pairs in (PAIRS,[('enp21s0','enp23s0'),('enp23s0','enp25s0'),('enp25s0','enp21s0')]):
   b=self.prepared(pairs)
   for _,dst in pairs:self.assertTrue(b.receiver_finished(dst,15_000_000_000))
   self.assertTrue(b.final_complete(19_000_000_000,True,True))
   for _,dst in pairs:self.assertTrue(b.ack(dst,19_000_000_000))
   for _,dst in pairs:self.assertTrue(b.cleaned(dst,True))
   self.assertEqual(b.state,'PASS_PROTOCOL_MODEL')
 def test_faults(self):
  for fault in ('missing-ready','late-ready','bad-baseline','dead-baseline','generator','early-ack','missing-finish','late-final','dead-final','bad-final','late-ack','duplicate-ack','cleanup','cancel'):
   b=Barrier(PAIRS)
   if fault=='missing-ready':b.receiver_ready('enp21s0',15_000_000_000,0);b.baseline_complete(1,True,True)
   elif fault=='late-ready':b.receiver_ready('enp21s0',1,0)
   elif fault in ('bad-baseline','dead-baseline'):
    for _,dst in PAIRS:b.receiver_ready(dst,15_000_000_000,0)
    b.baseline_complete(1,fault!='dead-baseline',fault!='bad-baseline')
   else:
    b=self.prepared(finish_generator=fault!='generator')
    if fault=='generator':b.generator_complete(6_000_000_000,False)
    elif fault=='early-ack':b.ack('enp21s0',6_000_000_000)
    else:
     b.receiver_finished('enp21s0',15_000_000_000)
     if fault!='missing-finish':b.receiver_finished('enp23s0',15_000_000_000)
     b.final_complete(25_000_000_000 if fault=='late-final' else 19_000_000_000,fault!='dead-final',fault!='bad-final')
     if fault=='late-ack':b.ack('enp21s0',25_000_000_000)
     if fault=='duplicate-ack':b.ack('enp21s0',19_000_000_000);b.ack('enp21s0',19_000_000_000)
     if fault=='cleanup':b.ack('enp21s0',19_000_000_000);b.ack('enp23s0',19_000_000_000);b.cleaned('enp21s0',False)
     if fault=='cancel':b.fail('Cancelled')
   with self.subTest(fault=fault):self.assertEqual(b.state,'ABORT')
   self.assertTrue(b.cleaned('enp25s0',True) is False) # No foreign resource cleanup.
 def test_bad_topology_and_time(self):
  for pairs in ([PAIRS[0]],PAIRS+[PAIRS[0]],[('enp0s31f6','enp21s0'),('enp21s0','enp0s31f6')]):
   with self.assertRaises(ValueError):Barrier(pairs)
  b=Barrier(PAIRS);b.receiver_ready('enp21s0',15_000_000_000,2)
  with self.assertRaises(ValueError):b.receiver_ready('enp23s0',15_000_000_000,1)
if __name__=='__main__':unittest.main(verbosity=2)
