import unittest
from fifo_trace_reference import Event,Trace
class Contract(unittest.TestCase):
 def test_ring_trigger_included_and_immutable(self):
  t=Trace(8)
  for i in range(12):t.take(Event(i,'return',512-i,0,0,True))
  bad=Event(12,'first_unsafe',166,167,0);t.take(bad,provisional_failure=True)
  t.take(Event(13,'commit',166,190,0),rejected_commit=True)
  r=t.read();self.assertEqual([e.cycle for e in r['events']],list(range(6,14)));self.assertTrue(r['wrapped']);self.assertEqual(r['first_unsafe'],bad)
  t.take(Event(14,'return',198,0,0,True));self.assertEqual(t.read(),r)
 def test_reverted_unsafe_is_not_published_as_reject(self):
  t=Trace();t.take(Event(1,'first_unsafe',134,135,0),provisional_failure=True)
  t.take(Event(2,'revert',134,190,0),revert=True);self.assertFalse(t.frozen);self.assertIsNone(t.failure)
  bad=Event(3,'first_unsafe',166,167,0);t.take(bad,provisional_failure=True);t.take(Event(4,'commit',166,190,0),rejected_commit=True);self.assertEqual(t.failure,bad)
 def test_same_edge_credit_not_already_available(self):
  t=Trace();t.take(Event(5,'first_unsafe',134,135,0,True),provisional_failure=True);self.assertEqual(t.failure.free,134);self.assertTrue(t.failure.return_credit)
 def test_reset_and_reject_invalid(self):
  t=Trace();t.take(Event(2,'start',512,1,0))
  with self.assertRaises(ValueError):t.take(Event(1,'return',512,0,0))
  with self.assertRaises(ValueError):t.take(Event(3,'commit',513,0,0))
  t.reset();self.assertEqual(t.read()['events'],());self.assertFalse(t.frozen)
if __name__=='__main__':unittest.main()
