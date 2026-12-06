#!/usr/bin/env python3
import unittest,zlib
from make_ingress_lengths_test import mixed_frame,LENGTHS
class Frames(unittest.TestCase):
 def test_all_lengths_identities_and_crc(self):
  for src in range(3):
   sizes=set();unique=set()
   for seq in range(256):
    f=mixed_frame(src,seq);sizes.add(len(f));self.assertNotIn(f,unique);unique.add(f)
    self.assertEqual(len(f),LENGTHS[(src+seq)%4]);self.assertEqual(f[14],seq)
    self.assertEqual(f[5],(src+1)%3+1);self.assertEqual(f[11],src+1)
    self.assertEqual(f[-4:],zlib.crc32(f[:-4]).to_bytes(4,'little'))
   self.assertEqual(sizes,set(LENGTHS))
 def test_range(self):
  for s,q in ((-1,0),(3,0),(0,-1),(0,256)):
   with self.assertRaises(ValueError):mixed_frame(s,q)
if __name__=='__main__':unittest.main(verbosity=2)
