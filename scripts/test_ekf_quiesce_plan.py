#!/usr/bin/env python3
import copy,json,unittest
from pathlib import Path
from plan_ekf_quiesce import make_plan,NICS
class Plan(unittest.TestCase):
 def inputs(self):
  r=Path(__file__).resolve().parents[1]/'evidence/ekf-isolation-preflight-2026-10-22'
  return json.loads((r/'isolation-preflight-v1.json').read_text()),json.loads((r/'isolation-preflight-v1-nm.json').read_text())
 def test_review_plan(self):
  plan=make_plan(*self.inputs());self.assertEqual(len(plan['actions']),12)
  for a in plan['actions']:
   self.assertIn(a['device'],NICS);self.assertIn('undo',a)
   if a['kind']=='command':
    for k in ('apply','undo'):
     self.assertFalse(set(a[k])&{'--permanent','connection','modify','delete','networking','off'})
  self.assertEqual(len(plan['profile_restoration']),1)
 def test_bad_inventory(self):
  for fault in ('extra-port','MAC','master','address','route','filter','ipv6','queue','manager','profile'):
   inv,nm=self.inputs();v=inv['ports']['enp21s0']
   if fault=='extra-port':inv['ports']['enp0s31f6']=copy.deepcopy(v)
   if fault=='MAC':j=json.loads(v['commands']['link']['stdout']);j[0]['address']='00:00:00:00:00:00';v['commands']['link']['stdout']=json.dumps(j)
   if fault=='master':v['master']='bridge'
   if fault=='address':j=json.loads(v['commands']['addresses']['stdout']);j[0]['addr_info']=[dict(family='inet',scope='global')];v['commands']['addresses']['stdout']=json.dumps(j)
   if fault=='route':v['commands']['routes4']['stdout']='[{"dst":"default"}]'
   if fault=='filter':v['commands']['filter_ingress']['stdout']='[{}]'
   if fault=='ipv6':v['ipv6']['accept_ra']='1'
   if fault=='queue':v['commands']['qdisc']['stdout']='[]'
   if fault=='manager':nm['enp21s0']['stdout']=nm['enp21s0']['stdout'].replace('GENERAL.NM-MANAGED:yes','GENERAL.NM-MANAGED:no')
   if fault=='profile':nm['active_candidate_profile']['stdout']=''
   with self.subTest(fault=fault),self.assertRaises(ValueError):make_plan(inv,nm)
if __name__=='__main__':unittest.main(verbosity=2)
