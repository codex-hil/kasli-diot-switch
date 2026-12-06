#!/usr/bin/env python3
import unittest,struct
from capture_afxdp_background import classify
class Classifier(unittest.TestCase):
 def frame(self,eth,payload=b''):return b'\0'*12+struct.pack('!H',eth)+payload
 def test_control_types(self):
  self.assertEqual(classify(self.frame(0x806,b'\0'*28)),'ARP')
  ip=bytearray(40);ip[0]=0x60;ip[6]=58
  self.assertEqual(classify(self.frame(0x86dd,ip)),'IPv6/ICMPv6')
  self.assertEqual(classify(self.frame(0x88cc,b'\0'*10)),'ETHERTYPE_88cc')
 def test_tuple(self):
  p=bytearray(46);p[0]=0x45;p[9]=17;p[12:20]=bytes.fromhex('c6120001c6120002');p[20:24]=struct.pack('!HH',49001,49000);p[28:32]=bytes.fromhex('be9be955')
  self.assertEqual(classify(self.frame(0x800,p)),'PKTGEN_TUPLE');p[6]=0x20
  self.assertEqual(classify(self.frame(0x800,p)),'IPv4/FRAGMENT');p[6]=0;p[28]^=1
  self.assertEqual(classify(self.frame(0x800,p)),'IPv4/OTHER')
 def test_vlan(self):
  self.assertEqual(classify(self.frame(0x8100,struct.pack('!HH',1,0x806)+b'\0'*28)),'VLAN/ARP')
  self.assertEqual(classify(self.frame(0x8100,b'')),'TRUNCATED_VLAN')
  self.assertEqual(classify(self.frame(0x8100,struct.pack('!HH',1,0x8100)*3)),'EXCESS_VLAN_DEPTH')
 def test_bounds(self):
  for n in range(14):self.assertEqual(classify(b'\0'*n),'TRUNCATED_ETHERNET')
  for n in range(20):self.assertEqual(classify(self.frame(0x800,b'\0'*n)),'TRUNCATED_IPV4')
  self.assertEqual(classify(self.frame(0x800,b'\0'*20)),'INVALID_IPV4')
  self.assertEqual(classify(self.frame(0x86dd,b'\0'*39)),'TRUNCATED_IPV6')
if __name__=='__main__':unittest.main(verbosity=2)
