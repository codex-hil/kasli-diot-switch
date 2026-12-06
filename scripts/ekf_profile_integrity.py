"""Read-only hashes for profiles associated with dedicated NICs; never stores secrets."""
import configparser,hashlib
from pathlib import Path
from plan_ekf_quiesce import NICS

def profile_hashes(directories,required_uuids=()):
 result={};found=set()
 for directory in map(Path,directories):
  if not directory.exists():continue
  paths=sorted(directory.glob('*.nmconnection'))
  if len(paths)>128:raise ValueError('Profile inventory limit')
  for p in paths:
   if p.is_symlink() or p.stat().st_size>1048576:raise ValueError('Unsafe/oversized profile')
   data=p.read_bytes();cfg=configparser.ConfigParser(interpolation=None,strict=True);cfg.read_string(data.decode())
   uuid=cfg.get('connection','uuid',fallback='');name=cfg.get('connection','interface-name',fallback='');mac=cfg.get('ethernet','mac-address',fallback='').lower()
   if uuid in required_uuids or name in NICS or mac in {x[0] for x in NICS.values()}:
    result[str(p)]=dict(uuid=uuid,sha256=hashlib.sha256(data).hexdigest());found.add(uuid)
 if not set(required_uuids)<=found:raise ValueError('Required profile not found on disk')
 return result
