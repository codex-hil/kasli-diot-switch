#!/usr/bin/env python3
import tempfile,unittest
from pathlib import Path
from ekf_profile_integrity import profile_hashes
class Profiles(unittest.TestCase):
 def test_related_only_and_change(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);owned=p/'owned.nmconnection';owned.write_text('[connection]\nuuid=one\ninterface-name=enp21s0\n')
   (p/'other.nmconnection').write_text('[connection]\nuuid=other\ninterface-name=enp0s31f6\n')
   before=profile_hashes([p],['one']);self.assertEqual(len(before),1);self.assertEqual(list(before)[0],str(owned))
   owned.write_text(owned.read_text()+'autoconnect=false\n');self.assertNotEqual(before,profile_hashes([p],['one']))
 def test_missing_required(self):
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaises(ValueError):profile_hashes([d],['missing'])
 def test_symlink_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);(p/'target').write_text('data');(p/'bad.nmconnection').symlink_to(p/'target')
   with self.assertRaises(ValueError):profile_hashes([d])
if __name__=='__main__':unittest.main(verbosity=2)
