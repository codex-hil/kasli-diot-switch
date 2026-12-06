#!/usr/bin/env python3
import unittest
from afxdp_group_barrier import Barrier
from afxdp_group_snapshot import acquire_phase
PAIRS=[('enp21s0','enp23s0'),('enp23s0','enp21s0')]
class Phases(unittest.TestCase):
 def test_phases_no_ack(self):
  b=Barrier(PAIRS);clock=[0];calls=[]
  for _,dst in PAIRS:b.receiver_ready(dst,15_000_000_000,0)
  def capture(*args,**kwargs):
   calls.append((args[4],args[6]));clock[0]+=3_000_000_000
   return dict(status='CAPTURED_GROUP_ATTACHED_NOT_CONSERVATION_SIGNOFF',nic={n:{} for _,n in PAIRS})
  alive=lambda:{n:True for _,n in PAIRS}
  acquire_phase(b,None,0,'unused','baseline',alive,now=lambda:clock[0],capture_fn=capture)
  self.assertEqual(b.state,'GENERATING');self.assertEqual(calls,[('baseline',11_000_000_000)])
  b.generator_complete(4_000_000_000,True);clock[0]=15_000_000_000
  for _,dst in PAIRS:b.receiver_finished(dst,clock[0])
  acquire_phase(b,None,0,'unused','final',alive,now=lambda:clock[0],capture_fn=capture)
  self.assertEqual(b.state,'ACK');self.assertEqual(b.acks,set());self.assertEqual(calls[-1],('final',24_000_000_000))
 def test_refusal_and_capture_errors(self):
  for fault in ('missing-ready','missing-finish','capture','bad-report','detached','late'):
   b=Barrier(PAIRS);calls=[];clock=[0]
   for _,dst in PAIRS:
    if fault!='missing-ready' or dst=='enp21s0':b.receiver_ready(dst,15_000_000_000,0)
   phase='baseline'
   if fault=='missing-finish':b.baseline_complete(1,True,True);b.generator_complete(2,True);phase='final'
   def capture(*args,**kwargs):
    calls.append(args)
    if fault=='capture':raise RuntimeError('Tool failed')
    if fault=='late':clock[0]=12_000_000_000
    return dict(status='BAD' if fault=='bad-report' else 'CAPTURED_GROUP_ATTACHED_NOT_CONSERVATION_SIGNOFF',nic={n:{} for _,n in PAIRS})
   with self.subTest(fault=fault),self.assertRaises(RuntimeError):acquire_phase(b,None,0,'unused',phase,lambda:{n:fault!='detached' for _,n in PAIRS},now=lambda:clock[0],capture_fn=capture)
   self.assertEqual(b.state,'ABORT');self.assertEqual(b.acks,set())
   if fault.startswith('missing'):self.assertFalse(calls)
if __name__=='__main__':unittest.main(verbosity=2)
