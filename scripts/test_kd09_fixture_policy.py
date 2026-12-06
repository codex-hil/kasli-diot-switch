import copy,json,unittest
from pathlib import Path
from kd09_fixture_policy import specify,configuration_restored
from ekf_baseline_admission import require_baseline
from kd09_disconnected_restore import baseline
from verify_ekf_restore import compare_restore
from ekf_nm_profiles import fields
ROOT=Path(__file__).resolve().parents[1]
class Policy(unittest.TestCase):
 def setUp(self):
  o=json.loads((ROOT/'evidence/kd09-stability-hardware-v1-2026-10-27/results/observation/stability-0.json').read_text());self.i=o['inventory'];self.n=o['nm'];self.h=o['profiles'];self.m=o['management']
 def verify(self,i,n,h=None,m=None):return configuration_restored(self.i,self.n,i,n,before_hashes=self.h,after_hashes=self.h if h is None else h,before_management=self.m,after_management=self.m if m is None else m)
 def test_scope_and_original_guards(self):
  self.assertFalse(specify(self.i,self.n)['traffic'])
  for g in (require_baseline,baseline):
   with self.assertRaises(ValueError):g(self.i,self.n)
 def test_same_config_separate_claim(self):self.assertEqual(self.verify(self.i,self.n)['status'],'PASS_OFFLINE_CONFIGURATION_RESTORED_DYNAMIC_STATE_REPORTED');self.assertFalse(self.verify(self.i,self.n)['exact_runtime_restored'])
 def test_transient_report_not_exact_pass(self):
  n=copy.deepcopy(self.n);uuid=fields(n['enp23s0']['stdout'])['GENERAL.CON-UUID']
  n['enp23s0']['stdout']=n['enp23s0']['stdout'].replace('70 (connecting (getting IP configuration))','30 (disconnected)').replace('GENERAL.CON-UUID:'+uuid,'GENERAL.CON-UUID:')
  n['profiles'].pop(uuid)
  r=self.verify(self.i,n);self.assertTrue(r['status'].startswith('PASS_OFFLINE_CONFIGURATION'));self.assertIn('GENERAL.STATE',r['dynamic_changes']['enp23s0']);self.assertFalse(r['exact_runtime_restored'])
  self.assertEqual(compare_restore(self.i,self.i,self.n,n)['status'],'FAIL_RESTORE_STATE')

 def test_reject_changes(self):
  for f in ('managed','profilehash','management','default4','global6','unknownuuid'):
   i=copy.deepcopy(self.i);n=copy.deepcopy(self.n);h=m=None
   if f=='managed':n['enp21s0']['stdout']=n['enp21s0']['stdout'].replace('GENERAL.NM-MANAGED:yes','GENERAL.NM-MANAGED:no')
   if f=='profilehash':h={}
   if f=='management':m={}
   if f=='default4':i['ports']['enp21s0']['commands']['routes4']['stdout']='[{"dst":"default"}]'
   if f=='global6':i['ports']['enp21s0']['commands']['routes6']['stdout']='[{"dst":"2001:db8::/64","protocol":"kernel"}]'
   if f=='unknownuuid':n['enp21s0']['stdout']=n['enp21s0']['stdout'].replace('GENERAL.CON-UUID:\n','GENERAL.CON-UUID:unknown\n')
   with self.subTest(fault=f):self.assertEqual(self.verify(i,n,h,m)['status'],'FAIL_POLICY_RESTORATION_RETAIN_LEASES')
if __name__=='__main__':unittest.main()
