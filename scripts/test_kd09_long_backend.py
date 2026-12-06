import json,tempfile,unittest
from pathlib import Path
from kd09_long_stage import LongBackend,prerequisite
from kd09_sustained_contract import plan
from kd09_long_generator_profile import PROFILE
ROOT=Path(__file__).resolve().parents[1]
class Backend(unittest.TestCase):
 def test_prerequisite(self):self.assertEqual(prerequisite(ROOT/'evidence/kd09-high-rate-hardware-v1-2026-10-27')['status'],'PINNED_100K80K_V2_REVIEWED')
 def test_explicit_long_profile_and_timeout(self):
  with tempfile.TemporaryDirectory() as t:
   b=object.__new__(LongBackend);b.p=plan(PROFILE,reviewed_1s=True);b.directory=Path(t);b.base=ROOT/'scripts';b.owner=lambda:42;times=iter((1,11000000001));b.now=lambda:next(times);b.save=lambda *a:None
   calls=[]
   def tool(args,timeout):
    calls.append((args,timeout));Path(args[-1]).write_text(json.dumps(dict(status='CALIBRATION_CAPTURED_NOT_FORWARDING_SIGNOFF',cleanup='owned pktgen module unloaded',mode='single',source='enp23s0',destination='enp21s0',pairs=[['enp23s0','enp21s0']],count=800000,size_without_fcs=1514,requested_pps=80000,generator_result='Result: OK: 10000000(c2500000+d7500000) usec, 800000 (1514byte,0frags)\nerrors: 0\n')))
   b.tool=tool;r=b.generate(b.p,dict(generator_timeout_ns=12000000000));args,timeout=calls[0]
   self.assertEqual(args[args.index('--profile')+1],PROFILE);self.assertEqual(timeout,12);self.assertEqual(r['count'],800000)
 def test_unowned_generator_no_command(self):
  b=object.__new__(LongBackend);b.p=plan(PROFILE,reviewed_1s=True);b.owner=lambda:0
  with self.assertRaises(ValueError):b.generate(b.p,{})
if __name__=='__main__':unittest.main()
