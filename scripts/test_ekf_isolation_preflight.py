#!/usr/bin/env python3
import unittest
from collect_ekf_isolation_preflight import NICS,commands
class Inventory(unittest.TestCase):
 def test_readonly_allowlist(self):
  for name in NICS:
   for key,args in commands(name).items():
    self.assertIn(name,args);self.assertFalse(set(args)&{'add','del','delete','set','up','down','flush','modify','connect','disconnect','exec'})
 def test_management_rejected(self):
  for name in ('enp0s31f6','enp22s0','enp24s0','lo','eth0'):
   with self.assertRaises(ValueError):commands(name)
if __name__=='__main__':unittest.main(verbosity=2)
