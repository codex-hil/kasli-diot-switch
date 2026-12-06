"""Pure candidate admission; never relax the final exact restoration check."""
import json
from ipaddress import IPv6Address
from ekf_nm_profiles import fields,profile_records
from plan_ekf_quiesce import NICS,make_plan
from verify_ekf_restore import compare_restore

def require_baseline(inventory,nm):
 make_plan(inventory,nm)
 profiles=profile_records(nm)
 for n in NICS:
  uuid=fields(nm[n]['stdout']).get('GENERAL.CON-UUID')
  if not uuid or uuid not in profiles:raise ValueError(n+': disconnected baseline may autoconnect during restoration')
  rows=json.loads(inventory['ports'][n]['commands']['addresses']['stdout'])
  if len(rows)!=1:raise ValueError(n+': incomplete address baseline')
  addresses=rows[0]['addr_info']
  if len(addresses)!=1:raise ValueError(n+': one established IPv6 link-local required')
  a=addresses[0]
  if a.get('family')!='inet6' or a.get('scope')!='link' or not IPv6Address(a['local']).is_link_local or any(a.get(k) for k in ('tentative','dadfailed','deprecated')) or any(k in a.get('flags',[]) for k in ('tentative','dadfailed','deprecated')):
   raise ValueError(n+': unstable IPv6 baseline')
 return True

def require_matching_baselines(before,bnm,after,anm):
 require_baseline(before,bnm);require_baseline(after,anm)
 result=compare_restore(before,after,bnm,anm)
 if result['status']!='PASS_OBSERVED_RESTORE_STATE':raise ValueError('Baseline changed between observations: '+str(result['errors']))
 return dict(status='PASS_TWO_OBSERVED_BASELINES',scope='Admission only; does not guarantee future NM stability or replace strict final restoration')
