import copy,unittest
from kd09_passive_timeline import analyze
from kd09_passive_headers import classify
class Timeline(unittest.TestCase):
 def setUp(self):
  raw=bytes.fromhex('ffffffffffff00c08801f6420806');self.c=dict(status='PASS_BOUNDED_PASSIVE_OBSERVATION',started_ns=0,ended_ns=100,capped=False,socket_statistics={n:dict(packets=1,drops=0) for n in ('enp21s0','enp23s0','enp25s0')},rows=[dict(monotonic_ns=30,interface='enp23s0',packet_type=4,header_hex=raw.hex(),decoded=classify(raw))]);self.m=dict(attach_begin_ns=20,ready_ns=40,detach_begin_ns=60,detached_ns=80)
 def test_correlate(self):self.assertEqual(analyze(self.c,self.m)['counts'][0]['phase'],'attach')
 def test_drop_not_complete(self):self.c['socket_statistics']['enp23s0']['drops']=1;self.assertFalse(analyze(self.c,self.m)['capture_uncapped_no_socket_drops'])
 def test_reject_bad_data(self):
  for fault in ('missing','order','header','time'):
   c=copy.deepcopy(self.c);m=dict(self.m)
   if fault=='missing':m.pop('ready_ns')
   if fault=='order':m['ready_ns']=10
   if fault=='header':c['rows'][0]['decoded']['protocol']='IPv6'
   if fault=='time':c['rows'][0]['monotonic_ns']=101
   with self.subTest(fault=fault),self.assertRaises(ValueError):analyze(c,m)
if __name__=='__main__':unittest.main()
