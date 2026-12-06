"""Pure independent comparison; no hardware access or configuration writes."""
import json
from plan_ekf_quiesce import NICS,fields
from ekf_nm_profiles import profile_records

def compare_restore(before,after,before_nm,after_nm):
 errors=[]
 if set(before.get('ports',{}))!=set(NICS) or set(after.get('ports',{}))!=set(NICS):return dict(status='FAIL_RESTORE_INVENTORY',errors=['Exact dedicated NIC set required'])
 def parsed(port,key):
  r=port['commands'][key]
  if r.get('rc')!=0:raise ValueError('Missing '+key)
  return json.loads(r['stdout'])
 def canonical(rows):return sorted(json.dumps(x,sort_keys=True) for x in rows)
 for n,(mac,pci) in NICS.items():
  try:
   b=before['ports'][n];a=after['ports'][n]
   for obj in (b,a):
    link=parsed(obj,'link')
    if len(link)!=1 or link[0].get('ifname')!=n or link[0].get('address')!=mac or link[0].get('parentdev')!=pci or link[0].get('master') or link[0].get('xdp'):raise ValueError('Identity/master/XDP mismatch')
   for k in ('address','flags','mtu','carrier','operstate'):
    if b['sysfs'].get(k)!=a['sysfs'].get(k):errors.append(n+': sysfs '+k)
   for k in ('master','device','ipv6'):
    if b.get(k)!=a.get(k):errors.append(n+': '+k)
   for k in ('routes4','routes6','qdisc','filter_ingress','filter_egress'):
    if canonical(parsed(b,k))!=canonical(parsed(a,k)):errors.append(n+': '+k)
   def addr(port):
    rows=parsed(port,'addresses')
    if len(rows)!=1:raise ValueError('Address inventory incomplete')
    return canonical([{k:v for k,v in x.items() if k not in ('valid_life_time','preferred_life_time')} for x in rows[0]['addr_info']])
   if addr(b)!=addr(a):errors.append(n+': addresses')
   if before_nm[n].get('rc')!=0 or after_nm[n].get('rc')!=0:raise ValueError('Missing NM policy')
   bm=fields(before_nm[n]['stdout']);am=fields(after_nm[n]['stdout'])
   for k in ('GENERAL.NM-MANAGED','GENERAL.AUTOCONNECT','GENERAL.HWADDR','GENERAL.MTU','GENERAL.CON-UUID'):
    if k not in bm or k not in am or bm[k]!=am[k]:errors.append(n+': '+k)
  except (KeyError,TypeError,ValueError) as exc:errors.append(n+': '+str(exc))
 try:
  if profile_records(before_nm)!=profile_records(after_nm):errors.append('Profile map/policy changed')
 except (KeyError,TypeError,ValueError) as exc:errors.append('Profile policy missing/invalid: '+str(exc))
 return dict(status='PASS_OBSERVED_RESTORE_STATE' if not errors else 'FAIL_RESTORE_STATE',errors=errors,scope='Observed address/policy/queue state only; not NM internal-state or all persistent-profile bytes proof')
