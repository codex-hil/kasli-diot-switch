#!/usr/bin/env python3
import copy,json,unittest
from pathlib import Path
from ekf_nm_profiles import collect_profiles,profile_records,fields
from plan_ekf_quiesce import make_plan,NICS
from verify_ekf_restore import compare_restore
class Profiles(unittest.TestCase):
 def fixture(self,count=3):
  root=Path(__file__).resolve().parents[1]/'evidence/ekf-isolation-preflight-2026-10-22';inv=json.loads((root/'isolation-preflight-v1.json').read_text());old=json.loads((root/'isolation-preflight-v1-nm.json').read_text());nm={'profiles':{}}
  for index,n in enumerate(NICS):
   f=fields(old[n]['stdout']);uuid=f'00000000-0000-0000-0000-{index+1:012d}' if index<count else '';f['GENERAL.CON-UUID']=uuid;nm[n]=dict(rc=0,stdout='\n'.join(k+':'+v for k,v in f.items()),stderr='')
   if uuid:
    p=fields(old['active_candidate_profile']['stdout']);p.update({'connection.uuid':uuid,'connection.interface-name':n});nm['profiles'][uuid]=dict(rc=0,stdout='\n'.join(k+':'+v for k,v in p.items()),stderr='')
  return inv,nm
 def test_one_two_three_profiles(self):
  for count in (1,2,3):
   inv,nm=self.fixture(count);self.assertEqual(len(make_plan(inv,nm)['profile_restoration']),count);self.assertEqual(compare_restore(inv,copy.deepcopy(inv),nm,copy.deepcopy(nm))['status'],'PASS_OBSERVED_RESTORE_STATE')
 def test_malformed_or_incomplete_map(self):
  for fault in ('missing','extra','map-uuid','interface','method','duplicate'):
   inv,nm=self.fixture();uuid=next(iter(nm['profiles']));record=nm['profiles'][uuid]
   if fault=='missing':del nm['profiles'][uuid]
   if fault=='extra':nm['profiles']['ffffffff-ffff-ffff-ffff-ffffffffffff']=dict(record,stdout=record['stdout'].replace(uuid,'ffffffff-ffff-ffff-ffff-ffffffffffff'))
   if fault=='map-uuid':record['stdout']=record['stdout'].replace(uuid,'bad')
   if fault=='interface':record['stdout']=record['stdout'].replace('connection.interface-name:enp21s0','connection.interface-name:enp0s31f6')
   if fault=='method':record['stdout']=record['stdout'].replace('ipv4.method:auto','ipv4.method:manual')
   if fault=='duplicate':nm['enp23s0']['stdout']=nm['enp23s0']['stdout'].replace('GENERAL.CON-UUID:00000000-0000-0000-0000-000000000002','GENERAL.CON-UUID:'+uuid)
   with self.subTest(fault=fault),self.assertRaises(ValueError):make_plan(inv,nm)
 def test_partial_collection_saved_before_failure(self):
  inv,nm=self.fixture();saved=[]
  def tool(args):
   if 'device' in args:return nm[args[-1]]['stdout']
   if len([s for s in saved if s['profiles']])>=1:raise RuntimeError('Next profile query failed')
   return nm['profiles'][args[-1]]['stdout']
  with self.assertRaises(RuntimeError):collect_profiles(tool,lambda j:saved.append(copy.deepcopy(j)))
  self.assertTrue(all(n in saved[-1] for n in NICS));self.assertEqual(len(saved[-1]['profiles']),1)
 def test_changed_profile_restore_rejected(self):
  inv,before=self.fixture();after=copy.deepcopy(before);u=next(iter(after['profiles']));after['profiles'][u]['stdout']+='\nnew-setting:yes'
  self.assertEqual(compare_restore(inv,inv,before,after)['status'],'FAIL_RESTORE_STATE')
if __name__=='__main__':unittest.main(verbosity=2)
