#!/usr/bin/env python3
import copy,json,tempfile,unittest
from pathlib import Path
from afxdp_stable_snapshot import snapshot
class Snapshots(unittest.TestCase):
 def run_case(self,fault=None,reuse=False):
  fixture=json.loads((Path(__file__).resolve().parents[1]/'evidence/afxdp-probe-hardware-2026-10-21/before-ready-window0.json').read_text());calls=[]
  if fault=='telemetry':fixture['sequence_gaps']=1
  if fault=='link':fixture['packets'][0]['link_mask']=6
  def watch(cmd,lease,timeout):
   calls.append(cmd)
   if cmd[0]=='ethtool':return dict(rc=0,timeout=fault=='nic-timeout',interrupted=False,output='rx_errors: 0\nrx_missed_errors: 0\ntx_errors: 0\n' if fault!='missing-stats' else '')
   Path(cmd[cmd.index('--output')+1]).write_text(json.dumps(fixture))
   return dict(rc=1 if fault=='capture' else 0,timeout=False,interrupted=False,output='')
  count=[0]
  def alive():count[0]+=1;return not (fault=='gone' and count[0]>1)
  with tempfile.TemporaryDirectory() as directory:
   reuse_path=Path(directory)/'prior.json'
   if reuse:reuse_path.write_text(json.dumps(fixture))
   result=snapshot(watch,0,'enp21s0',directory,'snap',alive,capture=reuse_path if reuse else None)
  return result,calls
 def test_success(self):
  result,calls=self.run_case();self.assertEqual(result['status'],'CAPTURED_ATTACHED_NOT_CONSERVATION_SIGNOFF');self.assertEqual(len(calls),2)
 def test_reuse_settled_window(self):
  result,calls=self.run_case(reuse=True);self.assertEqual(len(calls),1);self.assertEqual(calls[0][0],'ethtool')
 def test_failures(self):
  for fault in ('capture','telemetry','link','nic-timeout','missing-stats','gone'):
   with self.subTest(fault=fault),self.assertRaises((RuntimeError,ValueError)):self.run_case(fault)
if __name__=='__main__':unittest.main(verbosity=2)
