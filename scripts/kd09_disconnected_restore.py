"""Offline disconnected-baseline specification; no live execution admission.
Independent of the established active-baseline guard, which stays unchanged.
"""
import json
from plan_ekf_quiesce import make_plan,NICS,fields
from verify_ekf_restore import compare_restore

def baseline(inv,nm):
 p=make_plan(inv,nm)
 if nm.get('profiles')!={}:raise ValueError('No active profiles in disconnected scope')
 for n in NICS:
  f=fields(nm[n]['stdout']);v=inv['ports'][n]
  if f.get('GENERAL.STATE')!='30 (disconnected)' or f.get('GENERAL.CON-UUID')!='' or f.get('GENERAL.IP-IFACE')!='':raise ValueError('Exact disconnected NM baseline required')
  for key in ('addresses','routes6'):
   x=json.loads(v['commands'][key]['stdout'])
   if key=='addresses':
    if len(x)!=1 or x[0].get('addr_info')!=[]:raise ValueError('Addressless baseline required')
   elif x!=[dict(type='multicast',dst='ff00::/8',table='local',protocol='kernel',metric=256,flags=[],pref='medium')]:raise ValueError('Only exact observed kernel multicast route allowed')
 return p

def specify(first,first_nm,second,second_nm,management):
 p=baseline(first,first_nm);baseline(second,second_nm)
 comparison=compare_restore(first,second,first_nm,second_nm)
 if comparison['status']!='PASS_OBSERVED_RESTORE_STATE':raise ValueError('Unstable baseline')
 if not isinstance(management,dict) or management.get('peer')!='192.168.2.107' or type(management.get('route_device')) is not str or not management['route_device'] or management['route_device'] in NICS:raise ValueError('Independent management route observation required')
 return dict(status='OFFLINE_SPEC_ONLY_NOT_HARDWARE_ADMITTED',profile='kd09-disconnected-quiesce-restore-only',actions=p['actions'],management=management,restoration='Reverse every attempted action; require strict observed state, NM disconnected state and profile byte hashes unchanged. Any unknown/new activation retains leases; no guessed profile/delete/disconnect repair.',retry=False,traffic=False,restore_observations_required=2)

def restored(before,bnm,after,anm,*,profiles_before,profiles_after,management_before,management_after):
 report=compare_restore(before,after,bnm,anm);errors=list(report['errors'])
 try:baseline(after,anm)
 except (ValueError,KeyError,TypeError) as e:errors.append(str(e))
 if profiles_before!=profiles_after:errors.append('Persistent profile bytes changed')
 if management_before!=management_after:errors.append('Management route/identity changed')
 return dict(status='PASS_OFFLINE_DISCONNECTED_RESTORE_OBSERVATION' if not errors else 'FAIL_RESTORATION_RETAIN_LEASES',errors=errors,scope='One observed state only; two independent fresh observations required by specification; not deterministic NM restoration or hardware admission')
