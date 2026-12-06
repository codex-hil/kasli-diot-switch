import copy,unittest
from kd09_cycle_accounting import generator,conservation
from afxdp_sustained_plan import SUSTAINED_PAIRS
class Accounting(unittest.TestCase):
 def record(self):
  return dict(status='CALIBRATION_CAPTURED_NOT_FORWARDING_SIGNOFF',cleanup='owned pktgen module unloaded',mode='cycle',pairs=[list(p) for p in SUSTAINED_PAIRS],count=800000,size_without_fcs=1514,requested_pps=80000,generator_results={f'/proc/net/pktgen/{s}@kasli':'Result: OK: 10000000(c2500000+d7500000) usec, 800000 (1514byte,0frags)\nerrors: 0\n' for s,_ in SUSTAINED_PAIRS})
 def test_per_source_kernel_time(self):
  r=self.record();self.assertEqual(len(generator(r,1,11000000001)['sources']),3)
  for fault in ('burst','busy','missing','duplicate','errors','longcommand'):
   a=copy.deepcopy(r);key=next(iter(a['generator_results']));end=11000000001
   if fault=='burst':a['generator_results'][key]=a['generator_results'][key].replace('10000000(c2500000+d7500000)','1000(c250+d750)')
   if fault=='busy':a['generator_results'][key]=a['generator_results'][key].replace('d7500000','d7500010')
   if fault=='missing':a['generator_results'].pop(key)
   if fault=='duplicate':a['generator_results'][key]+=a['generator_results'][key]
   if fault=='errors':a['generator_results'][key]=a['generator_results'][key].replace('errors: 0','errors: 1')
   if fault=='longcommand':end=12000000002
   with self.subTest(fault=fault),self.assertRaises(ValueError):generator(a,1,end)
 def test_conservation(self):
  seq={s:dict(expected=800000,unique=800000,missing=0,duplicates=0,reordered=0,invalid_sequence=0,wrong_source=0,malformed_frames=0) for s,_ in SUSTAINED_PAIRS};banks={s:i for i,(s,_) in enumerate(SUSTAINED_PAIRS)}
  args=dict(sequences=seq,rx_delta=[800000]*3,tx_delta=[0]*3,bank_map=banks,link_reset_clean=True)
  self.assertEqual(conservation(**args)['unique'],2400000)
  for changed in (dict(rx_delta=[799999,800000,800001]),dict(rx_delta=[800017,800000,800000]),dict(tx_delta=[0,1,0]),dict(link_reset_clean=False),dict(bank_map={s:0 for s in seq})):
   with self.subTest(changed=changed),self.assertRaises(ValueError):conservation(**dict(args,**changed))
  bad=copy.deepcopy(seq);bad[next(iter(bad))].update(unique=799999,missing=1)
  with self.assertRaises(ValueError):conservation(**dict(args,sequences=bad))
if __name__=='__main__':unittest.main()
