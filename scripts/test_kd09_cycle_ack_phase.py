import unittest
from types import SimpleNamespace
from pathlib import Path
from unittest.mock import patch
from kd09_cycle_backend import Backend
@patch('kd09_cycle_backend.durable_write')
class Phase(unittest.TestCase):
 def backend(self,states):
  b=object.__new__(Backend);b.directory=Path('/unused');b.now=lambda:1;b.ready={n:dict(owned=40+i) for i,n in enumerate(states)};b.transport=SimpleNamespace(transcripts={n:SimpleNamespace(ifindex=5+i) for i,n in enumerate(states)})
  b.io=SimpleNamespace(inspect=lambda n:dict(ifindex=states[n][0],prog_id=states[n][1],drv_prog_id=states[n][1],skb_prog_id=0,hw_prog_id=0));return b
 def test_expected_detach_only_after_ack(self,_write):
  states={'a':(5,0),'b':(6,41),'c':(7,42)};b=self.backend(states)
  self.assertEqual(b.ack_owners({'a'}),{'a':40,'b':41,'c':42})
  with self.assertRaises(ValueError):b.ack_owners(set())
 def test_foreign_acked_pending_lost_and_index_changed(self,_write):
  for state in ({'a':(5,99),'b':(6,41),'c':(7,42)},{'a':(5,0),'b':(6,0),'c':(7,42)},{'a':(55,0),'b':(6,41),'c':(7,42)}):
   with self.subTest(state=state),self.assertRaises(ValueError):self.backend(state).ack_owners({'a'})
 def test_acked_may_still_be_attached(self,_write):self.assertEqual(len(self.backend({'a':(5,40),'b':(6,41),'c':(7,42)}).ack_owners({'a'})),3)
if __name__=='__main__':unittest.main()
