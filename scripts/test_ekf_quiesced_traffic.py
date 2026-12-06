#!/usr/bin/env python3
import json,tempfile,unittest
from pathlib import Path
from ekf_quiesced_traffic import traffic_result
from afxdp_load_profiles import PROFILES,profile_values
class Traffic(unittest.TestCase):
 def case(self,fault=None,profile="sanity"):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);probe=root/'probe';probe.touch();traffic=root/'traffic';calls=[]
   def watch(args,lease,timeout,**kw):
    calls.append((args,timeout,kw));traffic.mkdir();j=dict(configuration=profile_values(profile),status='PASS_SEQUENCE_TRIAL',independent_xdp_empty=True,independent_pcs_ready=True,pktgen_absent_after=True,measurement_scope='Attached pool only')
    rx=dict(status='PASS_SEQUENCES_NOT_THROUGHPUT',sequence_validation_pass=True,stable_snapshots=dict(ack_sent=True))
    if fault in ('independent_xdp_empty','independent_pcs_ready','pktgen_absent_after'):j[fault]=False
    if fault=='configuration':j['configuration']=dict(count=1,size=60,pps=1)
    if fault=='sequence':rx['sequence_validation_pass']=False
    if fault=='ack':rx['stable_snapshots']['ack_sent']=False
    if fault=='conservation':j['status']='FAIL'
    if fault!='missing':(traffic/'summary.json').write_text(json.dumps(j));(traffic/'receiver.json').write_text(json.dumps(rx))
    return dict(rc=1 if fault=='exit' else 0,timeout=fault=='timeout',interrupted=fault=='interrupt',output='')
   r=traffic_result(watch,root,probe,traffic,0,lambda:fault=='cancel',profile=profile)
   self.assertEqual(calls[0][0][calls[0][0].index('--count')+1],str(profile_values(profile)['count']));self.assertEqual(calls[0][0][calls[0][0].index('--pps')+1],str(profile_values(profile)['pps']));self.assertIn('--stable-snapshots',calls[0][0]);return r
 def test_success(self):self.assertTrue(self.case()['pass'])
 def test_all_profiles_forwarded(self):
  for profile in PROFILES:
   with self.subTest(profile=profile):self.assertTrue(self.case(profile=profile)['pass'])
 def test_failures(self):
  for fault in ('independent_xdp_empty','independent_pcs_ready','pktgen_absent_after','sequence','ack','conservation','missing','exit','timeout','interrupt','cancel','configuration'):
   with self.subTest(fault=fault):self.assertFalse(self.case(fault)['pass'])
if __name__=='__main__':unittest.main(verbosity=2)
