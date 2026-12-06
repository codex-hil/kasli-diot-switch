#!/usr/bin/env python3
import copy,json,unittest
from pathlib import Path
from afxdp_background_review import review
from afxdp_trial_checks import fpga_delta
class Review(unittest.TestCase):
 def fixture(self):
  p=Path(__file__).resolve().parents[1]/'evidence/ekf-quiesced-50k-matrix-hardware-2026-10-22/min-50k/traffic/receiver.json'
  return json.loads(p.read_text())
 def test_separate_scope(self):
  r=self.fixture();a=r['stable_snapshots']['after']['fpga']['packets'][-1]['banks'];a[0]['counters']['checked_eof']+=7;a[2]['counters']['checked_eof']+=9
  result=review(r,50000,2);self.assertEqual(result['source_ingress_excess_unattributed'],9);self.assertEqual(result['other_ingress_unattributed'],7)
  with self.assertRaises(ValueError):fpga_delta(r['stable_snapshots']['before']['fpga'],r['stable_snapshots']['after']['fpga'],50000)
 def test_foreign_and_accounting(self):
  r=self.fixture();r['run']['output']=r['run']['output'].replace('"foreign":0','"foreign":3').replace('"packets":50000','"packets":50003');self.assertEqual(review(r,50000,2)['receiver_foreign'],3)
  r['run']['output']=r['run']['output'].replace('"packets":50003','"packets":50002')
  with self.assertRaises(ValueError):review(r,50000,2)
 def test_failures(self):
  for fault in ('missing','ack','overflow','nic','zero-copy','wrong-bank','timeout','telemetry'):
   r=self.fixture();s=r['stable_snapshots'];bank=2
   if fault=='missing':r['run']['output']=r['run']['output'].replace('"missing":0','"missing":1')
   if fault=='ack':s['ack_sent']=False
   if fault=='overflow':s['after']['fpga']['packets'][-1]['banks'][2]['counters']['fifo_overflow']+=1
   if fault=='nic':s['after']['nic']['rx_missed_errors']+=1
   if fault=='zero-copy':r['run']['output']=r['run']['output'].replace('"zero_copy":true','"zero_copy":false')
   if fault=='wrong-bank':bank=0
   if fault=='timeout':r['run']['timeout']=True
   if fault=='telemetry':s['after']['fpga']['sequence_gaps']=1
   with self.subTest(fault=fault),self.assertRaises(ValueError):review(r,50000,bank)
if __name__=='__main__':unittest.main(verbosity=2)
