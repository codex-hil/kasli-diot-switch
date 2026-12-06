"""KD11 EKF collector for the pinned post-power-loss SSH server .13.
Historical KD09 collector is unchanged; no CLI or mutation auto-admission.
Caller must retain sorted local EKF+DIOT leases and canonical remote FD0 lease.
SSH_CONNECTION must be preserved from the current SSH session by outer harness.
"""
import fcntl,json,os,socket,time
from pathlib import Path
from run_afxdp_probe import watch
from ekf_static_review import capture_static
from ekf_quiesce_transaction import durable_write
from kd09_disconnected_io import DisconnectedAdapter
from plan_ekf_quiesce import NICS

def session_peer(text):
 parts=text.split()
 if len(parts)!=4 or parts[0]!='192.168.2.107' or parts[2]!='192.168.2.13' or any(not v.isdigit() or not 1<=int(v)<=65535 for v in (parts[1],parts[3])):raise ValueError('Actual reviewed SSH peer/server session required')
 return parts[0]

class LiveCollector:
 def __init__(self,directory,lease_fd=0):
  self.lease=lease_fd;self.directory=Path(directory);self.base=Path(__file__).resolve().parent;self.index=0
  self.check_lease();self.peer=session_peer(os.environ.get('SSH_CONNECTION',''))
  if Path('/sys/bus/usb/devices/1-1/idVendor').read_text().strip()!='0403' or Path('/sys/bus/usb/devices/1-1/idProduct').read_text().strip()!='6011':raise ValueError('Kasli USB identity mismatch')
  for n,(mac,pci) in NICS.items():
   if Path('/sys/class/net',n,'address').read_text().strip()!=mac or Path('/sys/class/net',n,'device').resolve().name!=pci:raise ValueError('DedicatedNICidentity mismatch')
  self.directory.mkdir(exist_ok=False);self.directory.chmod(0o700)
 def check_lease(self):
  if os.geteuid()!=0 or socket.gethostname()!='CODEX-HIL-STATION1' or self.lease!=0 or os.readlink('/proc/self/fd/0')!='/home/codex-hil/.cache/kasli-diot-usb1-1.lock':raise ValueError('Root/exacthost/canonicalFD0lease required')
  fcntl.flock(0,fcntl.LOCK_EX|fcntl.LOCK_NB)
 def bounded(self,args,lease,timeout):
  self.check_lease()
  if lease!=self.lease or not 0<timeout<=45:raise ValueError('Bounded samelease command required')
  started=time.monotonic_ns();r=watch(args,self.lease,timeout,grace=2)
  self.index+=1;durable_write(self.directory/f'command-{self.index}.json',dict(argv=args,started_ns=started,ended_ns=time.monotonic_ns(),result=r));return r
 def run(self,args):
  r=self.bounded(args,self.lease,6)
  if r['rc'] or r['timeout'] or r['interrupted']:raise RuntimeError('Bounded command failed; output archived')
  return r['output']
 def capability(self):
  version=self.run(['nmcli','--version']);help_text=self.run(['nmcli','device','help'])
  if any(word not in help_text for word in ('set','managed','autoconnect')):raise ValueError('Installednmcli lacks revieweddevicepolicy commands')
  durable_write(self.directory/'nmcli-capability.json',dict(version=version,help=help_text,status='REQUIRED_COMMAND_WORDS_PRESENT_NOT_MUTATION_PROOF'))
 def inventory(self,label):
  inv,nm,hashes=capture_static(self.bounded,self.base,self.directory,label,self.lease)
  return inv,nm
 def profiles(self):
  # Preserve all profile file hashes, including generic profiles without NIC binding.
  result={}
  import hashlib
  for directory in ('/etc/NetworkManager/system-connections','/run/NetworkManager/system-connections'):
   paths=sorted(Path(directory).glob('*.nmconnection'))
   if len(paths)>128:raise ValueError('Profile count limit')
   for p in paths:
    if p.is_symlink() or p.stat().st_size>1048576:raise ValueError('Unsafe profile')
    result[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest()
  return result
 def adapter(self,quiet_check,observer):
  self.capability()
  return DisconnectedAdapter(run=self.run,inventory=self.inventory,profiles=self.profiles,quiet_check=quiet_check,observer=observer,directory=self.directory)
