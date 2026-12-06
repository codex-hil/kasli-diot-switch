import copy,json,unittest
from pathlib import Path
from kd09_disconnected_restore import baseline,specify,restored
from ekf_baseline_admission import require_baseline
ROOT=Path(__file__).resolve().parents[1]
class Disconnected(unittest.TestCase):
 def setUp(self):
  p=ROOT/'evidence/kd09-idle-hardware-v1-2026-10-27/results/idle';self.i=json.loads((p/'static-0-inventory.json').read_text());self.n=json.loads((p/'static-0-nm.json').read_text());self.m=dict(peer='192.168.2.107',route_device='management-example-offline')
 def test_spec_and_old_guard(self):
  s=specify(self.i,self.n,self.i,self.n,self.m);self.assertFalse(s['traffic']);self.assertEqual(s['status'],'OFFLINE_SPEC_ONLY_NOT_HARDWARE_ADMITTED')
  with self.assertRaises(ValueError):require_baseline(self.i,self.n)
 def check(self,i=None,n=None,**kw):return restored(self.i,self.n,i or self.i,n or self.n,profiles_before={'hash':'original'},profiles_after=kw.get('profiles',{'hash':'original'}),management_before=self.m,management_after=kw.get('management',self.m))
 def test_restoration(self):self.assertEqual(self.check()['status'],'PASS_OFFLINE_DISCONNECTED_RESTORE_OBSERVATION')
 def test_negative_restore(self):
  for f in ('activating','uuid','address','routes','policy','profiles','management'):
   i=copy.deepcopy(self.i);n=copy.deepcopy(self.n);kw={}
   if f=='activating':n['enp21s0']['stdout']=n['enp21s0']['stdout'].replace('30 (disconnected)','40 (connecting)')
   if f=='uuid':n['enp21s0']['stdout']=n['enp21s0']['stdout'].replace('GENERAL.CON-UUID:\n','GENERAL.CON-UUID:new\n')
   if f=='address':i['ports']['enp21s0']['commands']['addresses']['stdout']='[{"addr_info":[{"family":"inet6","scope":"link","local":"fe80::1"}]}]'
   if f=='routes':i['ports']['enp21s0']['commands']['routes6']['stdout']='[{"dst":"default"}]'
   if f=='policy':n['enp21s0']['stdout']=n['enp21s0']['stdout'].replace('GENERAL.AUTOCONNECT:yes','GENERAL.AUTOCONNECT:no')
   if f=='profiles':kw['profiles']={'hash':'changed'}
   if f=='management':kw['management']={'route_device':'changed'}
   with self.subTest(fault=f):self.assertEqual(self.check(i,n,**kw)['status'],'FAIL_RESTORATION_RETAIN_LEASES')
 def test_management_guard(self):
  for dev in ('enp21s0','enp23s0','enp25s0',''):
   with self.assertRaises(ValueError):specify(self.i,self.n,self.i,self.n,dict(self.m,route_device=dev))
if __name__=='__main__':unittest.main()
