#!/usr/bin/env python3
import copy,json,unittest
from pathlib import Path
import test_ekf_nm_profiles as fixtures
from ekf_baseline_admission import require_baseline,require_matching_baselines
class Baseline(unittest.TestCase):
 def fixture(self):
  inv,nm=fixtures.Profiles().fixture(3)
  for index,n in enumerate(inv['ports']):
   inv['ports'][n]['commands']['addresses']['stdout']=json.dumps([dict(addr_info=[dict(family='inet6',scope='link',local=f'fe80::{index+1}',prefixlen=64)])])
  return inv,nm
 def test_matching_and_change(self):
  inv,nm=self.fixture();self.assertTrue(require_baseline(inv,nm))
  self.assertEqual(require_matching_baselines(inv,nm,copy.deepcopy(inv),copy.deepcopy(nm))['status'],'PASS_TWO_OBSERVED_BASELINES')
  changed=copy.deepcopy(inv);changed['ports']['enp23s0']['commands']['addresses']['stdout']=changed['ports']['enp23s0']['commands']['addresses']['stdout'].replace('fe80::2','fe80::99')
  with self.assertRaises(ValueError):require_matching_baselines(inv,nm,changed,nm)
 def test_unstable_addresses(self):
  for fault in ('missing','tentative','dadfailed','deprecated','flag','global'):
   inv,nm=self.fixture();r=inv['ports']['enp23s0']['commands']['addresses'];j=json.loads(r['stdout']);a=j[0]['addr_info'][0]
   if fault=='missing':j[0]['addr_info']=[]
   elif fault=='global':a['local']='2001:db8::1'
   elif fault=='flag':a['flags']=['tentative']
   else:a[fault]=True
   r['stdout']=json.dumps(j)
   with self.subTest(fault=fault),self.assertRaises(ValueError):require_baseline(inv,nm)
 def test_actual_failed_baseline_rejected(self):
  p=Path(__file__).resolve().parents[1]/'evidence/ekf-quiesced-50k-matrix-hardware-2026-10-22/max-50k'
  inv=json.loads((p/'before-inventory.json').read_text());nm=json.loads((p/'before-nm.json').read_text())
  with self.assertRaisesRegex(ValueError,'disconnected baseline'):require_baseline(inv,nm)
if __name__=='__main__':unittest.main(verbosity=2)
