import subprocess,sys,tempfile,unittest
from pathlib import Path
from panel_pktgen_calibrate import validate,pairs_for
from kd09_long_generator_profile import PROFILE
class Profile(unittest.TestCase):
 def test_exact_tuple_and_only_one_source(self):
  validate('enp23s0','enp21s0',800000,1514,80000,PROFILE,'single')
  self.assertEqual(pairs_for('single','enp23s0','enp21s0'),[('enp23s0','enp21s0')])
 def test_mutated_tuple_rejected(self):
  base=['enp23s0','enp21s0',800000,1514,80000,PROFILE,'single']
  for i,values in {0:['enp25s0'],1:['enp25s0','enp0s31f6'],2:[799999,800001,True],3:[60,1513],4:[20000,79999],6:['cycle','duplex','fanin']}.items():
   for v in values:
    a=base.copy();a[i]=v
    with self.subTest(i=i,v=v),self.assertRaises(ValueError):validate(*a)
 def test_generic_limit_unchanged(self):
  with self.assertRaises(ValueError):validate('enp23s0','enp21s0',800000,1514,80000)
  validate('enp23s0','enp21s0',100000,1514,80000)
 def test_cli_dry_run_has_no_output_side_effect(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'result.json';r=subprocess.run([sys.executable,str(Path(__file__).with_name('panel_pktgen_calibrate.py')),'--profile',PROFILE,'--mode','single','--src','enp23s0','--dst','enp21s0','--count','800000','--size','1514','--pps','80000','--output',str(p)],capture_output=True,text=True,timeout=5)
   self.assertEqual(r.returncode,0,r.stderr);self.assertIn('Dry run',r.stdout);self.assertFalse(p.exists())
if __name__=='__main__':unittest.main()
