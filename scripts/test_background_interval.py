import copy,unittest
from afxdp_background_interval import observer_interval,NICS
class Interval(unittest.TestCase):
 def fixture(self):
  return dict(status='PASS_OBSERVER_CAPTURE',coverage_complete=True,errors=[],started_monotonic_ns=1,ready_monotonic_ns=2,finished_monotonic_ns=30,counts={n:{'outgoing/ARP':1 if n=='enp21s0' else 0,'outgoing/PKTGEN_TUPLE':100,'incoming/ARP':3} for n in NICS},socket_statistics={n:dict(packets=104 if n=='enp21s0' else 103,drops=0) for n in NICS},background_events=dict(limit=4096,omitted=0,complete=True,events=[dict(interface='enp21s0',kind='ARP',monotonic_ns=15,captured_length=60,source='00c08801f640',destination='ffffffffffff')]))
 def test_complete(self):self.assertEqual(observer_interval(self.fixture(),3,29)['outgoing_background']['enp21s0'],1)
 def test_bad_coverage(self):
  mutations=[lambda r:r.update(ready_monotonic_ns=4),lambda r:r.update(finished_monotonic_ns=28),lambda r:r.update(errors=['timeout']),lambda r:r.update(coverage_complete=False),lambda r:r['socket_statistics']['enp21s0'].update(drops=1),lambda r:r['background_events'].update(omitted=1),lambda r:r['background_events'].update(limit=0),lambda r:r['background_events'].update(events=[]),lambda r:r['background_events']['events'][0].update(monotonic_ns=31),lambda r:r['background_events']['events'][0].update(interface='enp0s31f6'),lambda r:r['socket_statistics'].pop('enp23s0'),lambda r:r['background_events']['events'][0].update(source='invalid'),lambda r:r.update(ready_monotonic_ns=True)]
  for i,mutate in enumerate(mutations):
   r=self.fixture();mutate(r)
   with self.subTest(mutation=i),self.assertRaises(ValueError):observer_interval(r,3,29)
if __name__=='__main__':unittest.main()
