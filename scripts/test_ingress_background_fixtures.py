#!/usr/bin/env python3
import unittest,zlib
from make_ingress_background_test import background
class Background(unittest.TestCase):
 def test_frames(self):
  frames=[background(n) for n in range(6)]
  self.assertEqual(len(set(frames)),6)
  for n,f in enumerate(frames):
   self.assertEqual(len(f),64);self.assertEqual(f[:6],b'\xff'*6)
   self.assertEqual(f[6:12],b'\x02\0\0\0\0\x01');self.assertEqual(f[12:14],b'\x88\xb6')
   self.assertEqual(f[14],n);self.assertEqual(f[-4:],zlib.crc32(f[:-4]).to_bytes(4,'little'))
 def test_range(self):
  for n in (-1,6):
   with self.assertRaises(ValueError):background(n)
if __name__=='__main__':unittest.main(verbosity=2)
