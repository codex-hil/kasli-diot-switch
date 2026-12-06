#!/usr/bin/env python3
import copy,json,tempfile,unittest
from pathlib import Path
from run_afxdp_duplex import verify_reverse_proof
from run_afxdp_cycle import verify_third_proof
from afxdp_background_review import review
class Proof(unittest.TestCase):
 def case(self,fault=None,third=False):
  # Synthetic reversed variant; does not certify physical reverse traffic.
  p=Path(__file__).resolve().parents[1]/'evidence/afxdp-background-rx-v1-hardware-2026-10-22/sanity'
  s=json.loads((p/'summary.json').read_text());r=json.loads((p/'receiver.json').read_text());g=json.loads((p/'generator.json').read_text())
  bank=1 if third else 0;source='enp25s0' if third else 'enp21s0';verify=verify_third_proof if third else verify_reverse_proof
  r['stable_snapshots']['after']['fpga']['packets'][-1]['banks'][bank]['counters']['checked_eof']+=1000
  g.update(source=source,destination='enp23s0',pairs=[[source,'enp23s0']]);s['background_review']=review(r,1000,bank)
  if fault=='source':g['source']='enp23s0'
  if fault=='verdict':s['status']='FAIL'
  if fault=='static':s['static_policy_review']['status']='FAIL'
  if fault=='cleanup':s['independent_xdp_empty']=False
  if fault=='raw':r['run']['output']=r['run']['output'].replace('"missing":0','"missing":1')
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);trial=root/'reverse';trial.mkdir();pin='a'*64
   (root/'hashes.txt').write_text(('b'*64 if fault=='pin' else pin)+'  afxdp_rx_probe\n')
   for n,j in [('summary',s),('receiver',r),('generator',g)]:(trial/(n+'.json')).write_text(json.dumps(j))
   if fault:
    with self.assertRaises(ValueError):verify(trial,pin)
   else:self.assertEqual(verify(trial,pin)['source_bank'],bank)
 def test_accept_synthetic(self):self.case();self.case(third=True)
 def test_rejects(self):
  for f in ('source','verdict','static','cleanup','raw','pin'):
   with self.subTest(fault=f):self.case(f);self.case(f,third=True)
if __name__=='__main__':unittest.main(verbosity=2)
