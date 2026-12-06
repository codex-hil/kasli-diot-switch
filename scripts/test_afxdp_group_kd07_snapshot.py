#!/usr/bin/env python3
"""Real KD07 bytes through shared group capture; no hardware access."""
import copy,json,tempfile,unittest
from pathlib import Path
from afxdp_group_snapshot import snapshot_group,validate_group_fpga
ROOT=Path(__file__).resolve().parents[1]
class KD07GroupSnapshot(unittest.TestCase):
 def setUp(self):
  self.capture=json.loads((ROOT/'evidence/kd07-max80k-source25-v1-2026-10-24/results/max-80k/receiver.json').read_text())['stable_snapshots']['before']['fpga']
 def test_real_raw_window(self):validate_group_fpga(self.capture)
 def test_reject_mutations(self):
  for fault in ('raw','decoded','version','gap','stale','missing'):
   c=copy.deepcopy(self.capture)
   if fault=='raw':c['raw_hex']='00'+c['raw_hex'][2:]
   if fault=='decoded':c['packets'][-1]['tx_progress'][0]['counters']['accepted_byte_cycles']+=1
   if fault=='version':c['version']=True
   if fault=='gap':c['sequence_gaps']=1
   if fault=='stale':c['generations_advance']=False
   if fault=='missing':c.pop('raw_hex')
   with self.subTest(fault=fault),self.assertRaises((ValueError,KeyError)):validate_group_fpga(c)
 def test_attached_capture_version(self):
  calls=[];ports=['enp21s0','enp23s0','enp25s0'];clock=[0]
  def watch(args,lease,timeout,**kwargs):
   calls.append(args);clock[0]+=100000000
   if '--output' in args:
    self.assertEqual(args[args.index('--version')+1],'7')
    Path(args[args.index('--output')+1]).write_text(json.dumps(self.capture))
   return dict(rc=0,timeout=False,interrupted=False,output='rx_errors: 0\nrx_missed_errors: 0\ntx_errors: 0\n')
  with tempfile.TemporaryDirectory() as d:
   r=snapshot_group(watch,0,ports,d,'baseline',lambda:dict.fromkeys(ports,True),5000000000,now=lambda:clock[0],version=7)
   self.assertEqual(r['fpga'],self.capture);self.assertEqual(set(r['nic']),set(ports))
  self.assertEqual(len(calls),4)
 def test_no_implicit_other_protocols(self):
  for v in (5,6,True,8):
   with self.subTest(version=v),self.assertRaises(ValueError):snapshot_group(None,0,[],'.','unused',None,1,version=v)
if __name__=='__main__':unittest.main(verbosity=2)
