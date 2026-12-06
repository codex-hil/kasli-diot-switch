"""Offline backend-driven closed80k V2 traffic transaction; no CLI.
Existing active-baseline runner and guard remain unchanged. Backend observations
must include fresh monotonic timestamps, profile byte hashes and management route.
"""
from kd09_fixture_policy_v2 import baseline as require_catalog_baseline,restored
from afxdp_fanin_executor import CleanupUnknown
from ekf_static_review import compare_static
from plan_ekf_quiesce import NICS
from ekf_quiesce_transaction import run_transaction

def execute(b,journal):
 first=b.observe('baseline1');second=b.observe('baseline2')
 if type(first['monotonic_ns']) is not int or type(second['monotonic_ns']) is not int or not 0<=first['monotonic_ns']<second['monotonic_ns']:raise ValueError('Two fresh ordered baseline observations required')
 if first['profiles']!=second['profiles'] or first['management']!=second['management']:raise ValueError('Profile/management baseline changed')
 require_catalog_baseline(first);spec=require_catalog_baseline(second)
 if first['configured_profiles']!=second['configured_profiles']:raise ValueError('Preoperationcatalog changed')
 spec['profile_schema_version']=2
 baseline=compare_static(first['inventory'],second['inventory'],first['nm'],second['nm'],first['profiles'],second['profiles'])
 if baseline['status']!='PASS_OBSERVED_STATIC_POLICY':raise ValueError('Configuration baseline changed')
 if second['management'].get('peer')!='192.168.2.107' or not second['management'].get('route_device') or second['management']['route_device'] in NICS:raise ValueError('Independent management path required')
 spec.update(traffic=True,trial_profile='kd09-single-800k-80k-10s',trial_frames=800000,calibration_frames=1000,proof_frames=1000)
 reports=[];child_unknown=False
 def trial():
  nonlocal child_unknown
  try:r=b.run_single_trial()
  except CleanupUnknown:
   child_unknown=True;raise
  if r.get('pass') is not True or r.get('traffic_generated') is not True or r.get('profile')!='kd09-single-800k-80k-10s' or r.get('count')!=800000 or r.get('calibration_frames')!=1000 or r.get('proof_frames')!=1000 or r.get('result',{}).get('status')!='PASS_OFFLINE_LOSSLESS_SUSTAINED_ACCOUNTING' or r.get('result',{}).get('count')!=800000:raise ValueError('Closed800k80k trial receipt required')
  return r
 def verify_quiet():
  return b.quiet() is True and b.observe_only().get('pass') is True
 def verify():
  previous=second['monotonic_ns']
  for label in ('restored1','restored2'):
   obs=b.observe(label)
   if type(obs['monotonic_ns']) is not int or obs['monotonic_ns']<=previous:raise ValueError('Stale restoration observation')
   previous=obs['monotonic_ns']
   report=restored(second,obs);reports.append(report)
  return all(r['status']=='PASS_CONFIGURATION_V2_PRECONFIGURED_PROFILE_BYTES' for r in reports)
 state=run_transaction(spec,journal,b.apply,b.undo,verify_quiet,trial,verify,b.stop)
 state['restore_observations']=reports
 state['retain_leases']=state['status']=='FAIL_RESTORATION' or child_unknown
 state['child_cleanup_unknown']=child_unknown
 state['exact_runtime_restored']=False
 state['scope']='Separate configuration-only transaction; transientNM differences reported, no exactruntime or loadqualification'
 if state['status']=='PASS_CALLBACK_TRANSACTION_RESTORED':state['status']='PASS_LONG80K_V2_CONFIGURED_PROFILES_CONFIGURATION_RESTORED'
 b.save(state);return state
