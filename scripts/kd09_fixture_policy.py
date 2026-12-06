"""Separate configuration-restoration diagnostic specification, offline only.
Does not change exact-state guards or retroactively pass any failed trial.
"""
import json
from ipaddress import ip_address,ip_network
from plan_ekf_quiesce import make_plan,NICS,fields
from ekf_nm_profiles import profile_records
from ekf_static_review import compare_static

def _local_only(inv):
 for n in NICS:
  v=inv['ports'][n]
  for key in ('addresses','routes4','routes6'):
   row=v['commands'][key]
   if row.get('rc')!=0:raise ValueError('Missing network state')
   data=json.loads(row['stdout'])
   if key=='addresses':
    if len(data)!=1:raise ValueError('Single NIC address record required')
    for a in data[0]['addr_info']:
     if a.get('family')!='inet6' or a.get('scope')!='link' or not ip_address(a['local']).is_link_local:raise ValueError('Only IPv6 link-local addresses permitted')
   elif key=='routes4':
    if data:raise ValueError('IPv4 route appeared')
   else:
    for r in data:
     if r.get('gateway') or r.get('protocol')!='kernel' or r.get('table','main') not in ('main','local'):raise ValueError('Nonlocal/gateway route')
     dst=ip_network(r.get('dst','::/0'),strict=False)
     if dst.version!=6 or not(dst.subnet_of(ip_network('fe80::/10')) or str(dst)=='ff00::/8'):raise ValueError('Nonlinklocal IPv6 route')

def specify(inv,nm):
 p=make_plan(inv,nm);_local_only(inv)
 if any(fields(nm[n]['stdout']).get('GENERAL.STATE') not in ('30 (disconnected)','70 (connecting (getting IP configuration))') for n in NICS):raise ValueError('Only observed30/70 mixed initial fixture scope')
 return dict(status='OFFLINE_CONFIGURATION_SPEC_NOT_HARDWARE_ADMISSION',actions=p['actions'],scope='ExactNICconfiguration/profilebytes/management restoration; transientNMstate/address changes separatelyreported, not exactruntime restoration',traffic=False,retry=False)

def configuration_restored(before,bnm,after,anm,*,before_hashes,after_hashes,before_management,after_management):
 report=compare_static(before,after,bnm,anm,before_hashes,after_hashes);errors=list(report['errors']);original=profile_records(bnm);current=profile_records(anm)
 try:
  _local_only(after)
  for n in NICS:
   f=fields(anm[n]['stdout'])
   if f.get('GENERAL.STATE') not in ('30 (disconnected)','70 (connecting (getting IP configuration))','100 (connected)'):raise ValueError('Unreviewed NM restoration state')
   uuid=f.get('GENERAL.CON-UUID')
   if uuid and (uuid not in original or uuid not in current or current[uuid]!=original[uuid]):raise ValueError('Unexpected/changed active profile')
  if before_management!=after_management:raise ValueError('Management path changed')
 except (ValueError,KeyError,TypeError) as e:errors.append(str(e))
 return dict(status='PASS_OFFLINE_CONFIGURATION_RESTORED_DYNAMIC_STATE_REPORTED' if not errors else 'FAIL_POLICY_RESTORATION_RETAIN_LEASES',errors=errors,dynamic_changes=report['dynamic_changes'],exact_runtime_restored=False,scope='Configuration-only observation, not replay of in-flightDHCP/NMstate or hardware/load qualification')
