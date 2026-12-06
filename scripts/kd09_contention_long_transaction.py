"""Offline backend-driven closed two-to-one contention V2 traffic transaction; no CLI.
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
 spec.update(traffic=True,trial_profile='kd09-contention-2x800k-1514b-80k-10s-v1',trial_frames=1600000,calibration_frames=2000,proof_frames=2000)
 reports=[];child_unknown=False
 def trial():
  nonlocal child_unknown
  try:r=b.run_contention_trial()
  except CleanupUnknown:
   child_unknown=True;raise
  if r.get('retain_leases') is not False:
   child_unknown=True;raise CleanupUnknown('Contention child cleanup not confirmed')
  if r.get('generator_parser_version')!=2 or r.get('status')!='PASS_OFFLINE_CONTENTION_LIFECYCLE_NOT_HW_SIGNOFF' or r.get('profile')!='kd09-contention-2x800k-1514b-80k-10s-v1' or r.get('calibration_frames')!=2000 or r.get('proof_frames')!=2000 or r.get('accounting',{}).get('status')!='PASS_OFFLINE_CONTENTION_ACCOUNTING_NOT_HARDWARE_SIGNOFF' or type(r.get('accounting',{}).get('unique')) is not int or type(r.get('accounting',{}).get('missing')) is not int or r['accounting']['unique']+r['accounting']['missing']!=1600000:raise ValueError('Closed contention receipt required')
  return dict(r,**{'pass':True,'traffic_generated':True})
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
 if state['status']=='PASS_CALLBACK_TRANSACTION_RESTORED':state['status']='PASS_CONTENTION_V2_CONFIGURED_PROFILES_CONFIGURATION_RESTORED'
 b.save(state);return state
