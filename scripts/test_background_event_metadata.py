#!/usr/bin/env python3
"""No sockets/hardware: bounded metadata and host-only timing semantics."""
import unittest
from capture_afxdp_background import BackgroundEvents
class Events(unittest.TestCase):
 def test_bounded_identity_only(self):
  packet=bytes.fromhex('ffffffffffff00c08801f6420806')+b'secret_payload'
  log=BackgroundEvents(2)
  for stamp in (100,101,102):log.take('enp23s0','outgoing','ARP',packet,stamp)
  result=log.result();self.assertEqual(len(result['events']),2);self.assertEqual(result['omitted'],1);self.assertFalse(result['complete'])
  row=result['events'][0];self.assertEqual(row['source'],'00c08801f642');self.assertEqual(row['captured_length'],len(packet));self.assertNotIn('secret_payload',str(result))
  self.assertEqual(set(row),{'interface','kind','monotonic_ns','captured_length','source','destination'})
 def test_exclusions(self):
  log=BackgroundEvents(1)
  for kind,direction in [('PKTGEN_TUPLE','outgoing'),('VLAN/PKTGEN_TUPLE','outgoing'),('ARP','incoming')]:log.take('enp21s0',direction,kind,b'',10)
  self.assertEqual(log.result()['events'],[]);self.assertTrue(log.result()['complete'])
  disabled=BackgroundEvents(0);disabled.take('enp21s0','outgoing','ARP',b'',1);self.assertEqual(disabled.result()['events'],[])
 def test_fail_closed(self):
  for limit in (-1,4097,True,1.5):
   with self.assertRaises(ValueError):BackgroundEvents(limit)
  for nic,stamp in [('enp0s31f6',10),('enp21s0',-1),('enp21s0',True)]:
   with self.assertRaises(ValueError):BackgroundEvents(1).take(nic,'outgoing','ARP',b'',stamp)
  log=BackgroundEvents(1);log.take('enp21s0','outgoing','ARP',b'',5)
  with self.assertRaises(ValueError):log.take('enp21s0','outgoing','ARP',b'',4)
if __name__=='__main__':unittest.main(verbosity=2)
