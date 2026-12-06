import json,shutil,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from kd09_cycle_settling_stage import SettlingCycleStage
from afxdp_sustained_plan import SUSTAINED_PAIRS
ROOT=Path(__file__).resolve().parents[1]
class Stage(unittest.TestCase):
 def case(self,fault=None):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);shutil.copy2(ROOT/'evidence/kd09-long-deployment-v1-2026-10-27/deploy/afxdp_rx_probe',root/'afxdp_rx_probe');(root/'hashes.txt').write_text('synthetic');out=root/'out';out.mkdir();calls=[];reads={};proofcalls=[]
   c=SimpleNamespace(base=ROOT/'scripts',directory=out,lease=0)
   stage=SettlingCycleStage(c,root,ROOT/'evidence/kd09-long-hardware-v1-2026-10-27')
   def tool(args,timeout):
    calls.append(args)
    if args[0]=='ethtool':
     n=args[-1];reads[n]=reads.get(n,0)+1;q=0 if fault=='queue' else 1
     return '\n'.join([f'rx_queue_{i}_packets: {1000 if reads[n]%2==0 and i==q else 0}' for i in range(4)]+['rx_errors: 0','rx_missed_errors: 0','tx_errors: 0'])
    if timeout==90:
     (out/'source-proof-command.json').write_text('synthetic');return ''
    src=args[args.index('--src')+1];dst=args[args.index('--dst')+1]
    Path(args[-1]).write_text(json.dumps(dict(status='CALIBRATION_CAPTURED_NOT_FORWARDING_SIGNOFF',cleanup='owned pktgen module unloaded',mode='single',source=src,destination=dst,pairs=[[src,dst]],count=1000,size_without_fcs=60,requested_pps=1000,generator_result='Result: OK: 1000000(c1+d999999) usec, 1000 (60byte,0frags)\nerrors: 0\n')));return ''
   stage.tool=tool
   def proof(p,s,d,v):proofcalls.append((s,d,v));return 2 if fault=='proof' else 1
   with patch('kd09_cycle_settling_stage.QuietObserver') as quiet,patch('kd09_cycle_settling_stage.source_proof',side_effect=proof),patch('kd09_cycle_settling_stage.StationIO'),patch('kd09_cycle_settling_stage.Backend') as backend:
    backend.return_value.run.return_value=dict(status='PASS_OFFLINE_CYCLE_LIFECYCLE_ACCOUNTING',retain_leases=False)
    if fault:
     with self.assertRaises(ValueError):stage.run()
     backend.assert_not_called()
    else:
     r=stage.run();self.assertEqual(r['calibration_frames'],3000);self.assertEqual(proofcalls,[(s,d,9) for s,d in SUSTAINED_PAIRS]);self.assertEqual(len(list((out/'cycle-stage').glob('source-proof-command-*'))),3);self.assertEqual(len(backend.call_args.args[3]),3)
 def test_three_distinct_calibration_and_proofs(self):self.case()
 def test_queue_or_proof_failure_prevents_cycle(self):
  for f in ('queue','proof'):
   with self.subTest(f=f):self.case(f)
if __name__=='__main__':unittest.main()
