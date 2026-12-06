"""Read-only baseline classification. Never executes or selects mutation policy.
Three observations only; both existing admission contracts remain unchanged.
"""
from plan_ekf_quiesce import NICS,fields
from ekf_baseline_admission import require_baseline
from kd09_disconnected_restore import baseline
from verify_ekf_restore import compare_restore

def classify(obs):
 inv,nm=obs['inventory'],obs['nm'];reasons={}
 states={n:fields(nm[n]['stdout']).get('GENERAL.STATE') for n in NICS}
 for mode,guard in (('ACTIVE',require_baseline),('DISCONNECTED',baseline)):
  try:
   guard(inv,nm)
   expected='100 (connected)' if mode=='ACTIVE' else '30 (disconnected)'
   if any(v!=expected for v in states.values()):raise ValueError('Transition or mixed NM state')
  except (ValueError,KeyError,TypeError) as e:reasons[mode]=str(e)
  else:return dict(kind=mode,states=states)
 return dict(kind='NOT_ELIGIBLE',states=states,reasons=reasons)

def review(observations):
 if not isinstance(observations,list) or len(observations)!=3:raise ValueError('Exactly3read-onlyobservations required')
 times=[x['monotonic_ns'] for x in observations]
 if any(type(v) is not int or v<0 for v in times) or any(b-a<5_000_000_000 for a,b in zip(times,times[1:])):raise ValueError('Threefreshsamples at least5s apart required')
 rows=[classify(o) for o in observations];errors=[]
 for a,b in zip(observations,observations[1:]):
  r=compare_restore(a['inventory'],b['inventory'],a['nm'],b['nm'])
  if r['status']!='PASS_OBSERVED_RESTORE_STATE':errors+=r['errors']
  if a['profiles']!=b['profiles']:errors.append('Profilehashes changed')
  if a['management']!=b['management']:errors.append('Managementrouteidentity changed')
 kinds={r['kind'] for r in rows}
 eligible=len(kinds)==1 and 'NOT_ELIGIBLE' not in kinds and not errors
 return dict(status='OBSERVED_BASELINE_CANDIDATE_NOT_EXECUTION_ADMISSION' if eligible else 'NO_STABLE_ELIGIBLE_BASELINE_OBSERVED',classifications=rows,errors=errors,scope='Threefiniteendpointobservations only, notNMinternalstability/no-future-activation proof; no automaticretry/mutation/load/5sstage')

def observe_three(backend):
 rows=[]
 for i in range(3):
  if rows:backend.wait_until(rows[-1]['monotonic_ns']+5_000_000_000)
  rows.append(backend.observe('stability-'+str(i)))
 result=review(rows);backend.save(dict(observations=rows,review=result));return result
