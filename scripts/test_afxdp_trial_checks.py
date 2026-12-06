#!/usr/bin/env python3
import copy,json,unittest
from pathlib import Path
from afxdp_trial_checks import nic_stats,nic_delta,fpga_delta
class Checks(unittest.TestCase):
 def fixture(self):
  a=json.loads((Path(__file__).resolve().parents[1]/'evidence/afxdp-probe-hardware-2026-10-21/before-ready-window0.json').read_text());b=copy.deepcopy(a)
  b['packets'][-1]['banks'][1]['counters']['checked_eof']+=1000
  return a,b
 def test_fpga_exact(self):
  a,b=self.fixture();self.assertEqual(fpga_delta(a,b,1000)[1]['checked_eof'],1000)
 def test_fpga_bad(self):
  for kind in ('loss','overflow','reset','schema','telemetry'):
   a,b=self.fixture()
   if kind=='loss':b['packets'][-1]['banks'][1]['counters']['checked_eof']-=1
   if kind=='overflow':b['packets'][-1]['banks'][1]['counters']['fifo_overflow']+=1
   if kind=='reset':b['packets'][-1]['banks'][1]['counters']['checked_eof']=0
   if kind=='schema':del b['packets'][-1]['banks'][1]['counters']['crc_error_cause']
   if kind=='telemetry':b['sequence_gaps']=1
   with self.subTest(kind=kind),self.assertRaises(ValueError):fpga_delta(a,b,1000)
 def test_nic(self):
  a=nic_stats('NIC statistics:\n rx_errors: 0\n rx_missed_errors: 7\n tx_errors: 0\n rx_packets: 100')
  self.assertEqual(nic_delta(a,dict(a,rx_packets=110))['rx_packets'],10)
  for b in (dict(a,rx_missed_errors=8),dict(a,rx_packets=0),dict(a,extra=0)):
   with self.assertRaises(ValueError):nic_delta(a,b)
 def test_missing_or_duplicate(self):
  for t in ('rx_errors: 0','rx_errors: 0\nrx_errors: 0'):
   with self.assertRaises(ValueError):nic_stats(t)
if __name__=='__main__':unittest.main(verbosity=2)
