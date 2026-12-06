"""Offline backend-driven disconnected policy transaction; no live backend/CLI.
Existing active-baseline runner and guard remain unchanged. Backend observations
must include fresh monotonic timestamps, profile byte hashes and management route.
"""
from kd09_fixture_policy import specify,configuration_restored
from ekf_static_review import compare_static
from plan_ekf_quiesce import NICS
from ekf_quiesce_transaction import run_transaction
from afxdp_fanin_executor import CleanupUnknown

def execute(b,journal):
 first=b.observe('baseline1');second=b.observe('baseline2')
 if type(first['monotonic_ns']) is not int or type(second['monotonic_ns']) is not int or not 0<=first['monotonic_ns']<second['monotonic_ns']:raise ValueError('Two fresh ordered baseline observations required')
 if first['profiles']!=second['profiles'] or first['management']!=second['management']:raise ValueError('Profile/management baseline changed')
 specify(first['inventory'],first['nm']);spec=specify(second['inventory'],second['nm'])
 baseline=compare_static(first['inventory'],second['inventory'],first['nm'],second['nm'],first['profiles'],second['profiles'])
 if baseline['status']!='PASS_OBSERVED_STATIC_POLICY':raise ValueError('Configuration baseline changed')
 if second['management'].get('peer')!='192.168.2.107' or not second['management'].get('route_device') or second['management']['route_device'] in NICS:raise ValueError('Independent management path required')
 spec.update(traffic=True,trial_profile='kd09-single-5s-20k',trial_frames=100000,calibration_frames=1000,proof_frames=1000)
 reports=[];child_unknown=False
 def trial():
  nonlocal child_unknown
  try:r=b.run_single_trial()
  except CleanupUnknown:
   child_unknown=True;raise
  if r.get('pass') is not True or r.get('traffic_generated') is not True or r.get('profile')!='kd09-single-5s-20k' or r.get('count')!=100000 or r.get('calibration_frames')!=1000 or r.get('proof_frames')!=1000 or r.get('result',{}).get('status')!='PASS_OFFLINE_LOSSLESS_SUSTAINED_ACCOUNTING' or r.get('result',{}).get('count')!=100000:raise ValueError('Closedquiescedtrial receipt required')
  return r
 def verify_quiet():
  return b.quiet() is True and b.observe_only().get('pass') is True
 def verify():
  previous=second['monotonic_ns']
  for label in ('restored1','restored2'):
   obs=b.observe(label)
   if type(obs['monotonic_ns']) is not int or obs['monotonic_ns']<=previous:raise ValueError('Stale restoration observation')
   previous=obs['monotonic_ns']
   report=configuration_restored(second['inventory'],second['nm'],obs['inventory'],obs['nm'],before_hashes=second['profiles'],after_hashes=obs['profiles'],before_management=second['management'],after_management=obs['management']);reports.append(report)
  return all(r['status']=='PASS_OFFLINE_CONFIGURATION_RESTORED_DYNAMIC_STATE_REPORTED' for r in reports)
 state=run_transaction(spec,journal,b.apply,b.undo,verify_quiet,trial,verify,b.stop)
 state['restore_observations']=reports
 state['retain_leases']=state['status']=='FAIL_RESTORATION' or child_unknown
 state['child_cleanup_unknown']=child_unknown
 state['exact_runtime_restored']=False
 state['scope']='Separate configuration-only transaction; transientNM differences reported, no exactruntime or loadqualification'
 if state['status']=='PASS_CALLBACK_TRANSACTION_RESTORED':state['status']='PASS_QUIESCED_SINGLE_5S_CONFIGURATION_DYNAMIC_REPORTED'
 b.save(state);return state
