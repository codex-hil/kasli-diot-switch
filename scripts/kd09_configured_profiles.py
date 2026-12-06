"""Read-only, non-secret metadata for explicitly NIC-bound configured profiles.
No activation, edits, exact-runtime claim or retroactive verdict changes.
"""
import configparser,hashlib,re
from pathlib import Path
from plan_ekf_quiesce import NICS,fields
from ekf_nm_profiles import profile_records
UUID=r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}'
def catalog(directories):
 result={}
 for directory in map(Path,directories):
  paths=sorted(directory.glob('*.nmconnection'))
  if len(paths)>128:raise ValueError('Profilecountlimit')
  for p in paths:
   if p.is_symlink() or p.stat().st_size>1048576:raise ValueError('Unsafeprofile')
   raw=p.read_bytes();cfg=configparser.ConfigParser(interpolation=None,strict=True)
   try:cfg.read_string(raw.decode())
   except (UnicodeError,configparser.Error):raise ValueError('Invalidprofileformat; rawcontentsnotreported') from None
   name=cfg.get('connection','interface-name',fallback='');mac=cfg.get('ethernet','mac-address',fallback='').lower()
   candidates=[n for n,(m,_) in NICS.items() if name==n or mac==m]
   if not candidates:continue
   if len(candidates)!=1:raise ValueError('AmbiguousNICbinding')
   n=candidates[0]
   if name and name!=n or mac and mac!=NICS[n][0]:raise ValueError('ConflictingNICbinding')
   u=cfg.get('connection','uuid',fallback='').lower()
   if not re.fullmatch(UUID,u) or u in result:raise ValueError('Invalid/duplicateUUID')
   result[u]=dict(path=str(p),sha256=hashlib.sha256(raw).hexdigest(),interface=n,mac=mac,ipv4_method=cfg.get('ipv4','method',fallback=''),ipv6_method=cfg.get('ipv6','method',fallback=''),autoconnect=cfg.get('connection','autoconnect',fallback='yes'))
 return result

def validate_activation(catalog_before,hashes_before,hashes_after,nm_after):
 if hashes_before!=hashes_after:raise ValueError('Profilefilebytes changed')
 current=profile_records(nm_after);activated=[]
 for n in NICS:
  uuid=fields(nm_after[n]['stdout']).get('GENERAL.CON-UUID')
  if not uuid:continue
  if uuid not in catalog_before or uuid not in current:raise ValueError('Unknown/unboundactiveUUID')
  c=catalog_before[uuid];f=current[uuid]
  if c.get('interface')!=n or c.get('mac') not in ('',NICS[n][0]):raise ValueError('WrongNICbinding')
  if not re.fullmatch(r'[0-9a-f]{64}',c.get('sha256','')) or hashes_before.get(c.get('path'))!=c['sha256']:raise ValueError('Catalognotanchoredtobaselinefilebytes')
  if c.get('ipv4_method')!='auto' or c.get('ipv6_method')!='auto' or c.get('autoconnect') not in ('yes','true','1'):raise ValueError('Unreviewedconfiguredpolicy')
  if any(f.get(k)!=v for k,v in {'connection.uuid':uuid,'connection.interface-name':n,'connection.autoconnect':'yes','ipv4.method':c['ipv4_method'],'ipv6.method':c['ipv6_method']}.items()):raise ValueError('Activepolicy/configuredmetadatamismatch')
  activated.append(dict(interface=n,uuid=uuid,path=c['path'],sha256=c['sha256']))
 return dict(status='PASS_ACTIVE_PROFILES_ANCHORED_TO_PRETEST_CONFIGURED_BYTES',active=activated,scope='UUID/binding/method/hasheligibility only; notwholeconfiguration/management/restoration or exactruntimeverdict')
