#!/usr/bin/env python3
"""Journal + allowlisted real callbacks + independent verifier, fake device state."""
import copy,json,tempfile,unittest
from pathlib import Path
from plan_ekf_quiesce import make_plan,NICS,fields
from ekf_quiesce_io import QuiesceIO
from ekf_quiesce_transaction import run_transaction
from verify_ekf_restore import compare_restore
class Integrated(unittest.TestCase):
 def case(self,fail=None):
  r=Path(__file__).resolve().parents[1]/'evidence/ekf-isolation-preflight-2026-10-22';before=json.loads((r/'isolation-preflight-v1.json').read_text());bnm=json.loads((r/'isolation-preflight-v1-nm.json').read_text());current=copy.deepcopy(before);nm=copy.deepcopy(bnm);mutations=[0];fired=[False]
  def set_nm(n,key,val):
   values=fields(nm[n]['stdout']);values[key]=val;nm[n]['stdout']='\n'.join(k+':'+v for k,v in values.items())+'\n'
  def run(cmd):
   if cmd[:2]==['ip','-j']:return current['ports'][cmd[-1]]['commands']['link']['stdout']
   if cmd[:2]==['nmcli','-g']:return fields(nm[cmd[-1]]['stdout'])[cmd[2]]
   if cmd[:2]==['sysctl','-n']:return current['ports'][cmd[-1].split('.')[3]]['ipv6']['disable_ipv6']
   if cmd[0]=='nmcli':
    n=cmd[5];prop=cmd[6];set_nm(n,'GENERAL.AUTOCONNECT' if prop=='autoconnect' else 'GENERAL.NM-MANAGED',cmd[7])
   elif cmd[:2]==['sysctl','-w']:
    key,val=cmd[-1].split('=');n=key.split('.')[3];current['ports'][n]['ipv6']['disable_ipv6']=val
   elif cmd[:4]==['ip','link','set','dev']:pass
   else:raise AssertionError(cmd)
   index=mutations[0];mutations[0]+=1
   if fail==index and not fired[0]:fired[0]=True;raise TimeoutError('Mutation applied but command timed out')
   return ''
  io=QuiesceIO(run);plan=make_plan(before,bnm)
  def quiet():return all(fields(nm[n]['stdout'])['GENERAL.NM-MANAGED']=='no' and current['ports'][n]['ipv6']['disable_ipv6']=='1' for n in NICS)
  def restored():return compare_restore(before,current,bnm,nm)['status']=='PASS_OBSERVED_RESTORE_STATE'
  with tempfile.TemporaryDirectory() as d:
   result=run_transaction(plan,Path(d)/'journal',io.execute,lambda a:io.execute(a,undo=True),quiet,lambda:{'pass':True},restored)
  return result,restored()
 def test_success(self):
  result,restored=self.case();self.assertEqual(result['status'],'PASS_CALLBACK_TRANSACTION_RESTORED');self.assertTrue(restored)
 def test_all_ambiguous_timeouts(self):
  for i in range(12):
   with self.subTest(index=i):
    result,restored=self.case(i);self.assertEqual(result['status'],'FAIL_TEST_RESTORED');self.assertTrue(restored)
if __name__=='__main__':unittest.main(verbosity=2)
