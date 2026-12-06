#!/usr/bin/env python3
import unittest,zlib
from make_ingress_clock_test import frame
class Fixtures(unittest.TestCase):
 def test_all_identities_and_crc(self):
  for src in range(3):
   seen=set()
   for seq in range(256):
    f=frame(src,seq);self.assertEqual(len(f),1518);self.assertEqual(f[14],seq)
    self.assertEqual(f[5],(src+1)%3+1);self.assertEqual(f[11],src+1)
    self.assertEqual(f[-4:],zlib.crc32(f[:-4]).to_bytes(4,'little'));self.assertNotIn(f,seen);seen.add(f)
 def test_bounds(self):
  for src,seq in [(-1,0),(3,0),(0,-1),(0,256)]:
   with self.assertRaises(ValueError):frame(src,seq)
if __name__=='__main__':unittest.main(verbosity=2)
