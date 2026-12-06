import json,tempfile,unittest
from pathlib import Path
from test_kd09_disconnected_transaction import Model,ROOT
from kd09_fixture_transaction import execute
from ekf_nm_profiles import fields
class Dynamic(Model):
 def __init__(self,fault=None):
  super().__init__(fault);o=json.loads((ROOT/'evidence/kd09-stability-hardware-v1-2026-10-27/results/observation/stability-0.json').read_text());self.inv=o['inventory'];self.nm=o['nm']
 def observe(self,label):
  o=super().observe(label)
  if label.startswith('restored') and self.fault=='dynamic':
   uuid=fields(o['nm']['enp23s0']['stdout'])['GENERAL.CON-UUID'];o['nm']['enp23s0']['stdout']=o['nm']['enp23s0']['stdout'].replace('70 (connecting (getting IP configuration))','30 (disconnected)').replace('GENERAL.CON-UUID:'+uuid,'GENERAL.CON-UUID:');o['nm']['profiles'].pop(uuid)
  return o
class Transaction(unittest.TestCase):
 def run_case(self,f):
  b=Dynamic(f)
  with tempfile.TemporaryDirectory() as t:return execute(b,Path(t)/'journal')
 def test_dynamic_is_explicit(self):
  r=self.run_case('dynamic');self.assertEqual(r['status'],'PASS_FIXTURE_CONFIGURATION_TRANSACTION_DYNAMIC_REPORTED');self.assertFalse(r['exact_runtime_restored']);self.assertTrue(all(x['dynamic_changes']['enp23s0'] for x in r['restore_observations']))
 def test_faults_and_lease_retention(self):
  for f in ('timeout','cancel','quiet','observer','undo','stale','activate','profile'):
   with self.subTest(fault=f):
    r=self.run_case(f);self.assertFalse(r['status'].startswith('PASS'));self.assertEqual(r['retain_leases'],f in ('undo','stale','activate','profile'));self.assertFalse(r['exact_runtime_restored'])
if __name__=='__main__':unittest.main()
