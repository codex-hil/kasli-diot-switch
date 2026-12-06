"""Failure receipt coverage using synthetic packets and mocked I/O only."""
import unittest
from functools import reduce
from operator import xor
from test_kd09_single_executor import Backend
from kd09_single_executor import execute
from kd09_sustained_contract import plan
from afxdp_fanin_executor import CleanupUnknown
class Receipts(unittest.TestCase):
 def test_background_fail_retains_ack_and_counters(self):
  b=Backend();capture=b.capture_packet
  def packet(label):
   raw=capture(label)
   if label!='final':return raw
   r=bytearray(raw);r[34:42]=(int.from_bytes(r[34:42],'little')+22).to_bytes(8,'little');r[-1]=reduce(xor,r[:-1],0);return bytes(r)
  b.capture_packet=packet
  with self.assertRaisesRegex(ValueError,'Background exceeds'):execute(plan('kd09-single-1s-20k'),b)
  r=b.receipt;self.assertEqual(r['status'],'FAIL');self.assertTrue(r['ack_written']);self.assertEqual(r['ack_ns'],20_000_000_000);self.assertTrue(r['cleanup_confirmed']);self.assertEqual(r['rx_delta'],[22,0,20000]);self.assertEqual(r['receiver']['unique'],20000);self.assertIn('admission',r)
 def test_partial_start_no_invented_ack(self):
  b=Backend('launch')
  with self.assertRaises(RuntimeError):execute(plan('kd09-single-1s-20k'),b)
  self.assertNotIn('ack_ns',b.receipt);self.assertTrue(b.receipt['cancellation_confirmed'])
 def test_cleanup_unknown_retained(self):
  for f in ('cleanup','cancel','cancel_exception'):
   b=Backend(f)
   with self.assertRaises(CleanupUnknown):execute(plan('kd09-single-1s-20k'),b)
   self.assertEqual(b.receipt['status'],'CLEANUP_UNKNOWN_RETAIN_LEASES')
 def test_journal_error_does_not_hide_unknown_cleanup(self):
  b=Backend('cleanup')
  def fail(*a):raise OSError('disk unavailable')
  b.save=fail
  with self.assertRaises(CleanupUnknown) as e:execute(plan('kd09-single-1s-20k'),b)
  self.assertTrue(any('receipt write failed' in note for note in e.exception.__notes__))
if __name__=='__main__':unittest.main()
