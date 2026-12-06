import os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from kd09_disconnected_live import LiveCollector,session_peer
class LiveWiring(unittest.TestCase):
 def test_peer(self):
  self.assertEqual(session_peer('192.168.2.107 45000 192.168.2.12 22'),'192.168.2.107')
  for text in ('','192.168.2.1 45000 192.168.2.12 22','192.168.2.107 x 192.168.2.12 22','192.168.2.107 0 192.168.2.12 22','192.168.2.107 45000 192.168.2.33 22'):
   with self.assertRaises(ValueError):session_peer(text)
 def test_reject_before_directory_or_device_reads(self):
  with tempfile.TemporaryDirectory() as tmp,patch('kd09_disconnected_live.os.geteuid',return_value=1000):
   p=Path(tmp)/'new'
   with self.assertRaises(ValueError):LiveCollector(p)
   self.assertFalse(p.exists())
 def test_bounded_command_evidence_and_failures(self):
  with tempfile.TemporaryDirectory() as tmp:
   c=object.__new__(LiveCollector);c.lease=0;c.directory=Path(tmp);c.index=0;c.check_lease=lambda:None
   good=dict(rc=0,timeout=False,interrupted=False,output='version')
   with patch('kd09_disconnected_live.watch',return_value=good):self.assertEqual(c.run(['nmcli','--version']),'version')
   self.assertTrue((Path(tmp)/'command-1.json').exists())
   for changes in (dict(rc=1),dict(timeout=True),dict(interrupted=True)):
    with patch('kd09_disconnected_live.watch',return_value=dict(good,**changes)),self.assertRaises(RuntimeError):c.run(['nmcli','--version'])
   with self.assertRaises(ValueError):c.bounded(['ignored'],0,46)
 def test_capability_fail_closed(self):
  c=object.__new__(LiveCollector);c.run=lambda args:'unknown'
  with self.assertRaises(ValueError):c.capability()
if __name__=='__main__':unittest.main()
