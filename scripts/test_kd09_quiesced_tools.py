import tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from kd09_quiesced_single import QuiescedSingle
class Tools(unittest.TestCase):
 def test_closed_proof_budget(self):
  with tempfile.TemporaryDirectory() as t:
   calls=[];c=SimpleNamespace(base=Path('/frozen/scripts'),directory=Path(t),lease=0,check_lease=lambda:calls.append('lease'))
   q=QuiescedSingle(c,Path('/frozen'))
   with patch('kd09_quiesced_single.watch',return_value=dict(rc=0,timeout=False,interrupted=False,output='ok')) as w:
    self.assertEqual(q.tool(['python3','/frozen/scripts/run_afxdp_single.py'],90),'ok');self.assertEqual(w.call_args.args[2],90)
   self.assertEqual(calls,['lease']);self.assertTrue((Path(t)/'source-proof-command.json').exists())
 def test_wrong_long_command_rejected(self):
  q=QuiescedSingle(SimpleNamespace(base=Path('/frozen'),lease=0),Path('/frozen'))
  with patch('kd09_quiesced_single.watch') as w,self.assertRaises(ValueError):q.tool(['python3','other.py'],90)
  w.assert_not_called()
if __name__=='__main__':unittest.main()
