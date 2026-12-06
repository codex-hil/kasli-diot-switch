#!/usr/bin/env python3
import copy,json,unittest
from pathlib import Path
from ekf_static_review import compare_static
from verify_ekf_restore import compare_restore
class Static(unittest.TestCase):
 def fixture(self):
  p=Path(__file__).resolve().parents[1]/'evidence/ekf-quiesced-50k-matrix-hardware-2026-10-22/max-50k'
  return [json.loads((p/n).read_text()) for n in ('before-inventory.json','after-inventory.json','before-nm.json','after-nm.json','profiles-before.json','profiles-after.json')]
 def test_actual_dynamic_change_separate(self):
  values=self.fixture();r=compare_static(*values);self.assertEqual(r['status'],'PASS_OBSERVED_STATIC_POLICY');self.assertIn('GENERAL.CON-UUID',r['dynamic_changes']['enp23s0'])
  self.assertEqual(compare_restore(*values[:4])['status'],'FAIL_RESTORE_STATE')
 def test_static_changes_reject(self):
  for fault in ('mtu','sysctl','queue','profile','manager','pci','xdp'):
   v=self.fixture();a=v[1]['ports']['enp23s0']
   if fault=='mtu':a['sysfs']['mtu']='9000'
   if fault=='sysctl':a['ipv6']['disable_ipv6']='1'
   if fault=='queue':a['commands']['qdisc']['stdout']='[]'
   if fault=='profile':v[5]['extra']='changed'
   if fault=='manager':v[3]['enp23s0']['stdout']=v[3]['enp23s0']['stdout'].replace('GENERAL.NM-MANAGED:yes','GENERAL.NM-MANAGED:no')
   if fault in ('pci','xdp'):
    j=json.loads(a['commands']['link']['stdout']);j[0]['parentdev']='bad' if fault=='pci' else j[0]['parentdev']
    if fault=='xdp':j[0]['xdp']={'prog_id':1}
    a['commands']['link']['stdout']=json.dumps(j)
   with self.subTest(fault=fault):
    try:r=compare_static(*v)
    except ValueError:continue
    self.assertEqual(r['status'],'FAIL_STATIC_POLICY')
if __name__=='__main__':unittest.main(verbosity=2)
