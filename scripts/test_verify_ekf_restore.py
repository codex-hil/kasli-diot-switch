#!/usr/bin/env python3
import copy,json,unittest
from pathlib import Path
from verify_ekf_restore import compare_restore
class Restore(unittest.TestCase):
 def fixtures(self):
  r=Path(__file__).resolve().parents[1]/'evidence/ekf-isolation-preflight-2026-10-22';b=json.loads((r/'isolation-preflight-v1.json').read_text());nm=json.loads((r/'isolation-preflight-v1-nm.json').read_text());return b,copy.deepcopy(b),nm,copy.deepcopy(nm)
 def test_identical(self):self.assertEqual(compare_restore(*self.fixtures())['status'],'PASS_OBSERVED_RESTORE_STATE')
 def test_independent_differences(self):
  for fault in ('MAC','flags','ipv6','route','qdisc','filters','address','managed','uuid','profile','missing'):
   b,a,bnm,anm=self.fixtures();p=a['ports']['enp21s0']
   if fault=='MAC':v=json.loads(p['commands']['link']['stdout']);v[0]['address']='bad';p['commands']['link']['stdout']=json.dumps(v)
   if fault=='flags':p['sysfs']['flags']='0x1002'
   if fault=='ipv6':p['ipv6']['disable_ipv6']='1'
   if fault=='route':p['commands']['routes4']['stdout']='[{"dst":"default"}]'
   if fault=='qdisc':p['commands']['qdisc']['stdout']='[]'
   if fault=='filters':p['commands']['filter_egress']['stdout']='[{}]'
   if fault=='address':v=json.loads(p['commands']['addresses']['stdout']);v[0]['addr_info']=[];p['commands']['addresses']['stdout']=json.dumps(v)
   if fault=='managed':anm['enp21s0']['stdout']=anm['enp21s0']['stdout'].replace('GENERAL.NM-MANAGED:yes','GENERAL.NM-MANAGED:no')
   if fault=='uuid':anm['enp21s0']['stdout']=anm['enp21s0']['stdout'].replace('f9406ee0-ea4d-3982-9173-db7fdaf4faf8','other')
   if fault=='profile':anm['active_candidate_profile']['stdout']=''
   if fault=='missing':del a['ports']['enp25s0']
   with self.subTest(fault=fault):self.assertNotEqual(compare_restore(b,a,bnm,anm)['status'],'PASS_OBSERVED_RESTORE_STATE')
if __name__=='__main__':unittest.main(verbosity=2)
