import unittest
from copy import deepcopy
from kd09_contention_generator import PROFILE,normalize
from panel_pktgen_calibrate import validate,pairs_for
from kd09_contention_contract import SOURCES

class Generator(unittest.TestCase):
 def fixture(self):
  text='started: 1000000us stopped: 2250000us\nerrors: 0\nResult: OK: 1250000(c1000000+d250000) usec, 100000 (1514byte,0frags)'
  return dict(status='CALIBRATION_CAPTURED_NOT_FORWARDING_SIGNOFF',cleanup='owned pktgen module unloaded',
   profile=PROFILE,mode='fanin',pairs=[[s,'enp21s0'] for s in SOURCES],count=100000,size_without_fcs=1514,requested_pps=80000,
   generator_cpu_assignment=[dict(source=s,cpu=i) for i,s in enumerate(SOURCES)],
   generator_results={'/proc/net/pktgen/'+s+'@kasli':text for s in SOURCES})
 def test_positive(self):
  validate('enp23s0','enp21s0',100000,1514,80000,PROFILE,'fanin')
  self.assertEqual(pairs_for('fanin','enp23s0','enp21s0'),[(s,'enp21s0') for s in SOURCES])
  self.assertEqual(normalize(self.fixture(),0,1500000000)[SOURCES[0]]['count'],100000)
 def test_closed(self):
  for args in [(100000,1514,80000,None),(100,1514,80000,PROFILE),(100000,60,80000,PROFILE),(100000,1514,80001,PROFILE)]:
   with self.subTest(args=args):
    with self.assertRaises(ValueError):validate('enp23s0','enp21s0',*args,'fanin')
 def test_bad_records(self):
  for change in [lambda r:r.update(profile=None),lambda r:r.update(cleanup_error='failed'),lambda r:r.update(count=True),
    lambda r:r['generator_cpu_assignment'][1].update(cpu=0),lambda r:r.update(pairs=[]),
    lambda r:r['generator_results'].update({'foreign':'x'})]:
   r=self.fixture();change(r)
   with self.assertRaises(ValueError):normalize(r,0,1500000000)
 def test_kernel_faults(self):
  for before,after in [('errors: 0','errors: 1'),('100000 (','99999 ('),('d250000','d250010'),('2250000us','2250100us'),('1514byte','60byte'),('1250000(c','1250000(c')]:
   r=self.fixture();path=next(iter(r['generator_results']));t=r['generator_results'][path]
   r['generator_results'][path]=t+'\n'+t if before==after else t.replace(before,after)
   with self.assertRaises(ValueError):normalize(r,0,1500000000)
 def test_nonoverlap(self):
  r=self.fixture();path=list(r['generator_results'])[1]
  r['generator_results'][path]=r['generator_results'][path].replace('1000000us','2250001us').replace('2250000us','3500001us')
  with self.assertRaises(ValueError):normalize(r,0,1500000000)
 def test_command_budget(self):
  for start,end in [(0,1000000000),(0,3250000001),(True,1500000000),(2,1)]:
   with self.assertRaises(ValueError):normalize(self.fixture(),start,end)

if __name__=='__main__':unittest.main()
