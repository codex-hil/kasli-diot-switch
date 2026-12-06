"""Offline backend-driven disconnected policy transaction; no live backend/CLI.
Existing active-baseline runner and guard remain unchanged. Backend observations
must include fresh monotonic timestamps, profile byte hashes and management route.
"""
from kd09_fixture_policy import specify,configuration_restored
from ekf_static_review import compare_static
from plan_ekf_quiesce import NICS
from ekf_quiesce_transaction import run_transaction

def execute(b,journal):
 first=b.observe('baseline1');second=b.observe('baseline2')
 if type(first['monotonic_ns']) is not int or type(second['monotonic_ns']) is not int or not 0<=first['monotonic_ns']<second['monotonic_ns']:raise ValueError('Two fresh ordered baseline observations required')
 if first['profiles']!=second['profiles'] or first['management']!=second['management']:raise ValueError('Profile/management baseline changed')
 specify(first['inventory'],first['nm']);spec=specify(second['inventory'],second['nm'])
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
   report=configuration_restored(second['inventory'],second['nm'],obs['inventory'],obs['nm'],before_hashes=second['profiles'],after_hashes=obs['profiles'],before_management=second['management'],after_management=obs['management']);reports.append(report)
  return all(r['status']=='PASS_OFFLINE_CONFIGURATION_RESTORED_DYNAMIC_STATE_REPORTED' for r in reports)
 state=run_transaction(spec,journal,b.apply,b.undo,b.quiet,b.observe_only,verify,b.stop)
 state['restore_observations']=reports
 state['retain_leases']=state['status']=='FAIL_RESTORATION'
 state['exact_runtime_restored']=False
 state['scope']='Separate configuration-only transaction; transientNM differences reported, no exactruntime or loadqualification'
 if state['status']=='PASS_CALLBACK_TRANSACTION_RESTORED':state['status']='PASS_FIXTURE_CONFIGURATION_TRANSACTION_DYNAMIC_REPORTED'
 b.save(state);return state
