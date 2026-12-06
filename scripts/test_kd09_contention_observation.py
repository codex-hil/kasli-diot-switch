import copy,json,unittest
from pathlib import Path
from kd09_contention_observation import interval,recovery,nics,NICS
ROOT=Path(__file__).resolve().parents[1]
class Raw(unittest.TestCase):
 def captures(self):
  p=ROOT/'evidence/kd09-recovery-hardware-v1-2026-10-26/results/overload'
  return [json.loads((p/n).read_text()) for n in ('final-attempt-0-kd9.json','recovery-final-kd9.json')]
 def test_actual_old_recovery_not_new_trial(self):
  a,z=self.captures();self.assertEqual(recovery(a,z)['rx_delta'],[0,1,1])
 def test_crc_stale_and_wrong_delta(self):
  a,z=self.captures()
  with self.assertRaises(ValueError):recovery(a,a)
  bad=copy.deepcopy(z);raw=bytearray.fromhex(bad['raw_hex']);raw[10]^=1;bad['raw_hex']=raw.hex()
  with self.assertRaises(ValueError):recovery(a,bad)
  with self.assertRaises(ValueError):recovery(z,a)
 def samples(self):
  b={n:dict(ifindex=i,owned=42 if n=='enp21s0' else 0,monotonic_ns=1,stats=dict(rx_errors=0,rx_missed_errors=0,tx_errors=0,rx_packets=0)) for n,i in NICS.items()}
  z=copy.deepcopy(b)
  for row in z.values():row['monotonic_ns']=2;row['stats']['rx_packets']=1
  return b,z
 def test_nics(self):
  a,z=self.samples();self.assertEqual(len(nics(a,z,42)),3)
 def test_nic_negatives(self):
  for kind in ('owner','index','time','error','bool','missing'):
   a,z=self.samples();row=z['enp23s0']
   if kind=='owner':row['owned']=99
   if kind=='index':row['ifindex']=99
   if kind=='time':row['monotonic_ns']=1
   if kind=='error':row['stats']['rx_errors']=1
   if kind=='bool':row['stats']['rx_errors']=False
   if kind=='missing':z.pop('enp25s0')
   with self.subTest(kind=kind),self.assertRaises(ValueError):nics(a,z,42)
if __name__=='__main__':unittest.main()
