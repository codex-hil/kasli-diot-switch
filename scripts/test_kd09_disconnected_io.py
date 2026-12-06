import copy,json,tempfile,unittest
from pathlib import Path
from kd09_disconnected_io import management_snapshot,DisconnectedAdapter
R=[dict(dst='192.168.2.107',dev='mgmt0',prefsrc='192.168.2.12')]
L=[dict(ifname='mgmt0',address='00:11:22:33:44:55',parentdev='0000:01:00.0',link_type='ether',operstate='UP')]
class IO(unittest.TestCase):
 def test_route(self):self.assertEqual(management_snapshot(R,L)['route_device'],'mgmt0')
 def test_bad_routes(self):
  for fault in ('testnic','down','master','identity','peer','source'):
   r=copy.deepcopy(R);l=copy.deepcopy(L)
   if fault=='testnic':r[0]['dev']='enp21s0';l[0]['ifname']='enp21s0'
   if fault=='down':l[0]['operstate']='DOWN'
   if fault=='master':l[0]['master']='bridge'
   if fault=='identity':l[0].pop('parentdev')
   if fault=='peer':r[0]['dst']='192.168.2.1'
   if fault=='source':r[0].pop('prefsrc')
   with self.subTest(fault=fault),self.assertRaises(ValueError):management_snapshot(r,l)
 def make(self,d):
  now=[1]
  def run(cmd):return json.dumps(R if cmd[1:4]==['-j','route','get'] else L)
  def pause(s):now[0]+=round(s*1e9)
  return DisconnectedAdapter(run=run,inventory=lambda _:({},{}),profiles=lambda:{},quiet_check=lambda:True,observer=lambda:dict(pass_=True,traffic_generated=False),directory=d,clock=lambda:now[0],pause=pause)
 def test_spacing_and_durable_receipts(self):
  with tempfile.TemporaryDirectory() as t:
   b=self.make(Path(t));a=b.observe('baseline1');c=b.observe('baseline2');self.assertGreaterEqual(c['monotonic_ns']-a['monotonic_ns'],1_000_000_000);self.assertTrue((Path(t)/'baseline2.json').exists())
 def test_management_change_before_write(self):
  with tempfile.TemporaryDirectory() as t:
   b=self.make(Path(t));b.observe('baseline1');b.route=lambda:dict(peer='changed')
   with self.assertRaises(ValueError):b.apply(dict(device='enp21s0'))
 def test_no_traffic_gate(self):
  with tempfile.TemporaryDirectory() as t:
   b=self.make(Path(t));b.observe('baseline1');b.observer=lambda:dict(traffic_generated=True)
   with self.assertRaises(ValueError):b.observe_only()
if __name__=='__main__':unittest.main()
