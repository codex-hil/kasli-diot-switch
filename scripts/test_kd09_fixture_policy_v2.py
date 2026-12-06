import copy,json,unittest
from pathlib import Path
from kd09_fixture_policy_v2 import baseline,restored
from ekf_nm_profiles import profile_records
ROOT=Path(__file__).resolve().parents[1]
U='3b2ad12a-2cfa-383f-9534-dde44fb462c4'
class V2(unittest.TestCase):
 def inputs(self):
  p=ROOT/'evidence/kd09-quiesced-five-hardware-v1-2026-10-27/results/transaction';b=json.loads((p/'baseline2.json').read_text());a=json.loads((p/'restored2.json').read_text())
  # Syntheticcatalogderivedfromarchivedread-onlycleanup metadata, nothistorical
  # pretestcatalogevidence. Used onlyas model forfutureobservations.
  cleanup=json.loads((p.parent/'cleanup-review.json').read_text());c={};records=dict(profile_records(b['nm']),**profile_records(a['nm']))
  for path,v in cleanup['configured_profile_hashes'].items():
   if v['uuid'] not in records:continue
   n=records[v['uuid']]['connection.interface-name'];c[v['uuid']]=dict(path=path,sha256=v['sha256'],interface=n,mac='',ipv4_method='auto',ipv6_method='auto',autoconnect='yes')
  for o,phase in ((b,'baseline2'),(a,'restored2')):o.update(catalog_version=1,catalog_phase=phase,configured_profiles=copy.deepcopy(c))
  return b,a
 def test_future_preconfigured_activation_model(self):
  b,a=self.inputs();baseline(b);r=restored(b,a);self.assertEqual(r['status'],'PASS_CONFIGURATION_V2_PRECONFIGURED_PROFILE_BYTES');self.assertFalse(r['exact_runtime_restored'])
 def test_historical_uncatalogued_snapshot_not_admitted(self):
  b,a=self.inputs();b.pop('configured_profiles');self.assertEqual(restored(b,a)['status'],'FAIL_CONFIGURATION_V2_RETAIN_LEASES')
 def test_negative(self):
  for f in ('version','phase','newuuid','file','binding','catalog','management','method','ipv6global'):
   b,a=self.inputs()
   if f=='version':b['catalog_version']=2
   if f=='phase':b['catalog_phase']='restored1'
   if f=='newuuid':b['configured_profiles']={};a['configured_profiles']={}
   if f=='file':a['profiles'][next(iter(a['profiles']))]='0'*64
   if f=='binding':b['configured_profiles'][U]['interface']='enp21s0';a['configured_profiles']=copy.deepcopy(b['configured_profiles'])
   if f=='catalog':a['configured_profiles'][U]['ipv4_method']='manual'
   if f=='management':a['management']={}
   if f=='method':a['nm']['profiles'][U]['stdout']=a['nm']['profiles'][U]['stdout'].replace('ipv4.method:auto','ipv4.method:manual')
   if f=='ipv6global':a['inventory']['ports']['enp21s0']['commands']['routes6']['stdout']='[{"dst":"::/0","protocol":"kernel"}]'
   with self.subTest(fault=f):self.assertEqual(restored(b,a)['status'],'FAIL_CONFIGURATION_V2_RETAIN_LEASES')
if __name__=='__main__':unittest.main()
