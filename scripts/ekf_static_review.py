"""Separate static-policy comparison; dynamic NM changes remain visible."""
import json
from plan_ekf_quiesce import NICS,fields

def compare_static(before,after,bnm,anm,bhash,ahash):
 errors=[];dynamic={}
 def parsed(obj,key):
  r=obj['commands'][key]
  if r.get('rc')!=0:raise ValueError('Missing '+key)
  return json.loads(r['stdout'])
 if set(before.get('ports',{}))!=set(NICS) or set(after.get('ports',{}))!=set(NICS):raise ValueError('Exact dedicated NIC set required')
 for n,(mac,pci) in NICS.items():
  b=before['ports'][n];a=after['ports'][n]
  for obj in (b,a):
   links=parsed(obj,'link')
   if len(links)!=1 or links[0].get('ifname')!=n or links[0].get('address')!=mac or links[0].get('parentdev')!=pci or links[0].get('master') or links[0].get('xdp') or obj.get('master') is not None:raise ValueError('Identity/master/XDP mismatch')
  for k in ('address','flags','mtu','carrier','operstate'):
   if k not in b['sysfs'] or k not in a['sysfs'] or b['sysfs'][k]!=a['sysfs'][k]:errors.append(n+': sysfs '+k)
  for k in ('device','ipv6'):
   if b.get(k)!=a.get(k):errors.append(n+': '+k)
  for k in ('qdisc','filter_ingress','filter_egress'):
   if parsed(b,k)!=parsed(a,k):errors.append(n+': '+k)
  for nm in (bnm,anm):
   if nm[n].get('rc')!=0:raise ValueError('Missing NM policy')
  bf=fields(bnm[n]['stdout']);af=fields(anm[n]['stdout'])
  for k in ('GENERAL.NM-MANAGED','GENERAL.AUTOCONNECT','GENERAL.HWADDR','GENERAL.MTU'):
   if k not in bf or k not in af or bf[k]!=af[k]:errors.append(n+': '+k)
  dynamic[n]={k:dict(before=parsed(b,k),after=parsed(a,k)) for k in ('addresses','routes4','routes6') if parsed(b,k)!=parsed(a,k)}
  for k in ('GENERAL.STATE','GENERAL.CON-UUID'):
   if bf.get(k)!=af.get(k):dynamic[n][k]=dict(before=bf.get(k),after=af.get(k))
 if bhash!=ahash:errors.append('Related profile files changed')
 return dict(status='PASS_OBSERVED_STATIC_POLICY' if not errors else 'FAIL_STATIC_POLICY',errors=errors,dynamic_changes=dynamic,scope='Observed static NIC policy/profile bytes only; dynamic addresses/routes/active state explicitly reported, not exact runtime restoration')

def capture_static(watch,base,directory,label,lease):
 """Read-only inventory; caller already holds all three shared leases."""
 import sys
 from pathlib import Path
 from ekf_nm_profiles import collect_profiles
 from ekf_profile_integrity import profile_hashes
 path=Path(directory)/(label+'-inventory.json')
 def tool(args):
  r=watch(args,lease,45)
  if r['rc'] or r['timeout'] or r['interrupted']:raise RuntimeError('Static inventory failed: '+str(args))
  return r['output']
 tool([sys.executable,str(Path(base)/'collect_ekf_isolation_preflight.py'),'--execute','--lock-fd','0','--output',str(path)])
 def save_nm(nm):(Path(directory)/(label+'-nm.json')).write_text(json.dumps(nm,indent=2)+'\n')
 nm=collect_profiles(tool,save_nm)
 hashes=profile_hashes(('/etc/NetworkManager/system-connections','/run/NetworkManager/system-connections'),set(nm['profiles']))
 (Path(directory)/(label+'-profile-hashes.json')).write_text(json.dumps(hashes,indent=2)+'\n')
 return json.loads(path.read_text()),nm,hashes
