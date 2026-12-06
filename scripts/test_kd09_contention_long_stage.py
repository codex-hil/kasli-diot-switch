"""Actual stage calibration/proof wiring, synthetic command/backend I/O."""
import json,shutil,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from kd09_contention_long_stage import ContentionStage
ROOT=Path(__file__).resolve().parents[1]
class Stage(unittest.TestCase):
 def case(self,fault=None):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);shutil.copy2(ROOT/'evidence/kd09-single-deployment-v1-2026-10-26/deploy/afxdp_rx_probe',root/'afxdp_rx_probe');(root/'hashes.txt').write_text('synthetic')
   out=root/'results';out.mkdir();packets=[0];calls=[]
   c=SimpleNamespace(base=ROOT/'scripts',directory=out,lease=0,check_lease=lambda:None)
   def run(cmd):
    if cmd[0]=='ip':return '[{"addr_info":[]}]'
    if cmd[0]=='sysctl':return '1'
    return 'yes' if fault=='policy' else 'no'
   c.run=run
   def bounded(cmd,lease,timeout):
    calls.append(cmd)
    if cmd[0]=='ethtool':
     q=0 if fault=='queue' else 1
     stats={f'rx_queue_{n}_packets':packets[0] if n==q else 0 for n in range(4)};stats.update(rx_errors=0,rx_missed_errors=0,tx_errors=0);text='\n'.join(k+': '+str(v) for k,v in stats.items())
    else:
     src=cmd[cmd.index('--src')+1];path=Path(cmd[-1]);packets[0]+=1000
     r=dict(status='CALIBRATION_CAPTURED_NOT_FORWARDING_SIGNOFF',cleanup='owned pktgen module unloaded',mode='single',source=src,destination='enp21s0',pairs=[[src,'enp21s0']],count=999 if fault=='calibration' else 1000,size_without_fcs=60,requested_pps=1000,generator_result='Result: OK: 1000000(c1+d999999) usec, 1000 (60byte,0frags)\nerrors: 0\n')
     path.write_text(json.dumps(r));text=''
    return dict(rc=0,timeout=False,interrupted=False,output=text)
   c.bounded=bounded
   with patch('kd09_quiesced_single.watch',return_value=dict(rc=1 if fault=='proof-process' else 0,timeout=False,interrupted=False,output='')),patch('kd09_contention_long_stage.source_proof',return_value=2 if fault=='proof' else 1),patch('kd09_contention_long_stage.Backend') as backend,patch('kd09_contention_long_stage.execute',return_value=dict(status='synthetic',retain_leases=False)) as executor:
    stage=ContentionStage(c,root,ROOT/'evidence/kd09-contention-hardware-v2-2026-10-31',cancelled=lambda:fault=='cancel')
    if fault:
     with self.assertRaises((ValueError,RuntimeError)):stage.run()
     backend.assert_not_called();executor.assert_not_called()
    else:
     r=stage.run();self.assertEqual(r['calibration_frames'],2000);self.assertEqual(r['proof_frames'],2000)
     self.assertEqual(packets[0],2000);backend.assert_called_once();executor.assert_called_once()
     self.assertEqual(set(backend.call_args.args[2]),{'enp23s0','enp25s0'})
 def test_success(self):self.case()
 def test_refusals(self):
  for fault in ('policy','queue','calibration','proof-process','proof','cancel'):
   with self.subTest(fault=fault):self.case(fault)
if __name__=='__main__':unittest.main()
