"""KD11 finite traffic within the qualified configuration-only fixture lifecycle.
No standalone CLI or automatic hardware admission.
Existing active-baseline runner and guard remain unchanged. Backend observations
must include fresh monotonic timestamps, profile byte hashes and management route.
"""
from kd09_fixture_policy_v2 import baseline as require_catalog_baseline,restored
from ekf_static_review import compare_static
from plan_ekf_quiesce import NICS
from ekf_quiesce_transaction import run_transaction

def execute(b,journal):
 first=b.observe('baseline1');second=b.observe('baseline2')
 if type(first['monotonic_ns']) is not int or type(second['monotonic_ns']) is not int or not 0<=first['monotonic_ns']<second['monotonic_ns']:raise ValueError('Two fresh ordered baseline observations required')
 if first['profiles']!=second['profiles'] or first['management']!=second['management']:raise ValueError('Profile/management baseline changed')
 require_catalog_baseline(first);spec=require_catalog_baseline(second)
 if first['configured_profiles']!=second['configured_profiles']:raise ValueError('Preoperationcatalog changed')
 spec.update(profile_schema_version=2,traffic=True,trial_profile='kd11-concurrent4-21504data-92reply')
 baseline=compare_static(first['inventory'],second['inventory'],first['nm'],second['nm'],first['profiles'],second['profiles'])
 if baseline['status']!='PASS_OBSERVED_STATIC_POLICY':raise ValueError('Configuration baseline changed')
 if second['management'].get('peer')!='192.168.2.107' or not second['management'].get('route_device') or second['management']['route_device'] in NICS:raise ValueError('Independent management path required')
 reports=[]
 def verify():
  previous=second['monotonic_ns']
  for label in ('restored1','restored2'):
   obs=b.observe(label)
   if type(obs['monotonic_ns']) is not int or obs['monotonic_ns']<=previous:raise ValueError('Stale restoration observation')
   previous=obs['monotonic_ns']
   report=restored(second,obs);reports.append(report)
  return all(r['status']=='PASS_CONFIGURATION_V2_PRECONFIGURED_PROFILE_BYTES' for r in reports)
 def trial():
  # Consume the full passive quiet window BEFORE changing the FPGA image.
  if b.observe_only().get('pass') is not True:raise ValueError('Passive quiet proof failed')
  result=b.run_kd11_trial()
  if result.get('status')!='PASS_FINITE_KD11_TRIAL_KD09_RESTORED' or result.get('trial_passed') is not True or result.get('restored_kd09') is not True or result.get('traffic',{}).get('status')!='PASS4_CASES_7_CONCURRENT_SOURCES_21504_NIC_DATA_92_REPLIES' or result.get('traffic',{}).get('cases')!=4 or result.get('traffic',{}).get('data_frames')!=21504 or result.get('traffic',{}).get('replies')!=92:raise ValueError('Incomplete KD11 trial or FPGA restoration')
  return dict(**{'pass':True},traffic_generated=True,physical=result)
 state=run_transaction(spec,journal,b.apply,b.undo,b.quiet,trial,verify,b.stop)
 state['restore_observations']=reports
 state['retain_leases']=state['status']=='FAIL_RESTORATION' or b.child_cleanup_unknown
 if b.child_cleanup_unknown:state['status']='FAIL_CHILD_CLEANUP_UNKNOWN_RETAIN_LEASES'
 state['exact_runtime_restored']=False
 state['scope']='Separate configuration-only transaction; transientNM differences reported, no exactruntime, throughput or soak qualification'
 if state['status']=='PASS_CALLBACK_TRANSACTION_RESTORED':state['status']='PASS_KD11_CONCURRENT4_AND_HOST_CONFIGURATION_RESTORED'
 b.save(state);return state
