import copy,json,unittest
from pathlib import Path
from afxdp_fanin_live import raw_window
from kd09_cycle_observation import validate
ROOT=Path(__file__).resolve().parents[1]
class Observation(unittest.TestCase):
 def inputs(self):
  p=ROOT/'evidence/kd09-long-hardware-v1-2026-10-27/results/transaction/single-stage/trial'
  before=raw_window(json.loads(sorted(p.glob('baseline-attempt-*-kd9.json'))[-1].read_text()),9)[-1]
  after=raw_window(json.loads((p/'final-attempt-0-kd9.json').read_text()),9)[-1]
  names=('enp21s0','enp23s0','enp25s0');owners={n:41+i for i,n in enumerate(names)};ends={n:35000000000 for n in names};banks={n:i for i,n in enumerate(names)}
  stats=dict(rx_packets=0,rx_errors=0,rx_missed_errors=0,tx_errors=0)
  bn={n:dict(owned=owners[n],ifindex=5+i,monotonic_ns=1,stats=dict(stats)) for i,n in enumerate(names)}
  an=copy.deepcopy(bn)
  for row in an.values():row['monotonic_ns']=40000000000;row['stats']['rx_packets']=800000
  return dict(before_raw=before,after_raw=after,before_nic=bn,after_nic=an,owners=owners,receive_deadlines=ends,bank_map=banks)
 def test_actual_archived_raw_only_not_fabricated_cycle_pass(self):
  r=validate(**self.inputs());self.assertEqual(r['accounting']['rx_delta'],[0,0,800000]);self.assertTrue(r['accounting']['link_reset_clean'])
  # Actual archive is single-source; this does not assert cyclic conservation.
 def test_nic_owner_identity_time_error_and_missing_rejected(self):
  for fault in ('owner','identity','early','late','error','reset','missing'):
   args=self.inputs();row=args['after_nic']['enp23s0']
   if fault=='owner':row['owned']=99
   if fault=='identity':row['ifindex']=99
   if fault=='early':row['monotonic_ns']=34999999999
   if fault=='late':row['monotonic_ns']=44000000001
   if fault=='error':row['stats']['rx_errors']=1
   if fault=='reset':row['stats']['rx_packets']=-1
   if fault=='missing':args['after_nic'].pop('enp23s0')
   with self.subTest(fault=fault),self.assertRaises(ValueError):validate(**args)
 def test_raw_crc_stale_and_reset_rejected(self):
  for fault in ('crc','stale','reset'):
   args=self.inputs()
   if fault=='stale':args['after_raw']=args['before_raw']
   else:
    b=bytearray(args['after_raw']);b[10 if fault=='crc' else 458]^=1
    if fault=='reset':
     from functools import reduce
     from operator import xor
     b[-1]=reduce(xor,b[:-1],0)
    args['after_raw']=bytes(b)
   with self.subTest(fault=fault),self.assertRaises(ValueError):validate(**args)
if __name__=='__main__':unittest.main()
