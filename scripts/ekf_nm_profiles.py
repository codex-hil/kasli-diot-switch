"""Normalize observed profiles without creating or modifying NM connections."""
import re
def fields(text):return dict(line.split(':',1) for line in text.splitlines() if ':' in line)
PROFILE_FIELDS='connection.id,connection.uuid,connection.interface-name,connection.autoconnect,ipv4.method,ipv6.method'
def profile_records(nm):
 if 'profiles' in nm:
  if not isinstance(nm['profiles'],dict):raise ValueError('Invalid profile map')
  records=nm['profiles']
 else:
  old=nm.get('active_candidate_profile',{})
  if old.get('rc')!=0:raise ValueError('Missing profile inventory')
  uuid=fields(old.get('stdout','')).get('connection.uuid');records={uuid:old} if uuid else {}
 result={}
 for uuid,record in records.items():
  if not re.fullmatch(r'[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}',uuid):raise ValueError('Invalid UUID')
  if record.get('rc')!=0:raise ValueError('Missing profile settings')
  f=fields(record.get('stdout',''))
  if f.get('connection.uuid')!=uuid:raise ValueError('Profile map UUID mismatch')
  result[uuid]=f
 return result

def collect_profiles(tool,save_partial):
 from plan_ekf_quiesce import NICS
 nm={'profiles':{}};save_partial(nm)
 for n in NICS:
  text=tool(['nmcli','-t','-f','GENERAL','device','show',n]);nm[n]=dict(rc=0,stdout=text,stderr='');save_partial(nm)
 uuids={fields(nm[n]['stdout']).get('GENERAL.CON-UUID') for n in NICS}-{None,''}
 for uuid in sorted(uuids):
  if not re.fullmatch(r'[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}',uuid):raise ValueError('Invalid observed UUID')
  text=tool(['nmcli','-t','-f',PROFILE_FIELDS,'connection','show',uuid]);nm['profiles'][uuid]=dict(rc=0,stdout=text,stderr='');save_partial(nm)
 return nm
