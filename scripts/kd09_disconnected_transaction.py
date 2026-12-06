"""Offline backend-driven disconnected policy transaction; no live backend/CLI.
Existing active-baseline runner and guard remain unchanged. Backend observations
must include fresh monotonic timestamps, profile byte hashes and management route.
"""
from kd09_disconnected_restore import specify,restored
from ekf_quiesce_transaction import run_transaction

def execute(b,journal):
 first=b.observe('baseline1');second=b.observe('baseline2')
 if type(first['monotonic_ns']) is not int or type(second['monotonic_ns']) is not int or not 0<=first['monotonic_ns']<second['monotonic_ns']:raise ValueError('Two fresh ordered baseline observations required')
 if first['profiles']!=second['profiles'] or first['management']!=second['management']:raise ValueError('Profile/management baseline changed')
 spec=specify(first['inventory'],first['nm'],second['inventory'],second['nm'],second['management'])
 reports=[]
 def verify():
  previous=second['monotonic_ns']
  for label in ('restored1','restored2'):
   obs=b.observe(label)
   if type(obs['monotonic_ns']) is not int or obs['monotonic_ns']<=previous:raise ValueError('Stale restoration observation')
   previous=obs['monotonic_ns']
   report=restored(second['inventory'],second['nm'],obs['inventory'],obs['nm'],profiles_before=second['profiles'],profiles_after=obs['profiles'],management_before=second['management'],management_after=obs['management']);reports.append(report)
  return all(r['status']=='PASS_OFFLINE_DISCONNECTED_RESTORE_OBSERVATION' for r in reports)
 state=run_transaction(spec,journal,b.apply,b.undo,b.quiet,b.observe_only,verify,b.stop)
 state['restore_observations']=reports
 state['retain_leases']=state['status']=='FAIL_RESTORATION'
 state['scope']='Offline callback composition only, no live hardware admission, no traffic or5sstage'
 b.save(state);return state
