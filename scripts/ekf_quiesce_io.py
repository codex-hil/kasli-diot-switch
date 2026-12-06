"""Allowlisted bounded device operations. No standalone CLI or auto-execution."""
import fcntl,json,os,subprocess
from plan_ekf_quiesce import NICS
class QuiesceIO:
 def __init__(self,run=None,*,live=False,lock_fd=None):
  self.live=live;self.lock_fd=lock_fd
  if live:
   if run is not None:raise ValueError('No injected command runner in live mode')
   self._lease();self.run=self._system
  elif run is None:raise ValueError('Offline mode requires an explicit fake runner')
  else:self.run=run
 def _lease(self):
  if os.geteuid()!=0 or self.lock_fd is None or os.readlink(f'/proc/self/fd/{self.lock_fd}')!='/home/codex-hil/.cache/kasli-diot-usb1-1.lock':raise ValueError('Root/exact boardlease required')
  fcntl.flock(self.lock_fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 def _system(self,args):
  self._lease()
  r=subprocess.run(args,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=6)
  if r.returncode:raise RuntimeError('Command failed: '+str(args)+': '+r.stderr)
  return r.stdout
 def identity(self,name):
  if name not in NICS:raise ValueError('Not a dedicated NIC')
  mac,pci=NICS[name];j=json.loads(self.run(['ip','-j','-d','link','show','dev',name]))
  if len(j)!=1 or j[0].get('address')!=mac or j[0].get('parentdev')!=pci or j[0].get('ifname')!=name or j[0].get('master') or j[0].get('link_type')!='ether' or j[0].get('xdp'):raise RuntimeError('Device identity/master/XDP changed')
  return j[0]
 def canonical(self,action,undo=False):
  n=action.get('device')
  if n not in NICS:raise ValueError('Forbidden device')
  if action.get('kind')=='sysctl':
   if action.get('path')!='/proc/sys/net/ipv6/conf/'+n+'/disable_ipv6' or action.get('apply')!='1' or action.get('undo')!='0':raise ValueError('Forbidden sysctl action')
   return ['sysctl','-w','net.ipv6.conf.'+n+'.disable_ipv6='+('0' if undo else '1')],('sysctl','net.ipv6.conf.'+n+'.disable_ipv6','0' if undo else '1')
  if action.get('kind')!='command':raise ValueError('Unknown action')
  for prop,field in [('autoconnect','GENERAL.AUTOCONNECT'),('managed','GENERAL.NM-MANAGED')]:
   start=['nmcli','--wait','5','device','set',n,prop]
   if action.get('apply')==start+['no'] and action.get('undo')==start+['yes']:
    return start+['yes' if undo else 'no'],('nm',field,'yes' if undo else 'no')
  cmd=['ip','link','set','dev',n,'up']
  if action.get('apply')==cmd and action.get('undo')==cmd:return cmd,('link','UP',True)
  raise ValueError('Command not in fixed allowlist')
 def execute(self,action,*,undo=False):
  cmd,check=self.canonical(action,undo);n=action['device'];self.identity(n)
  try:self.run(cmd)
  except Exception as exc:
   # Timeout/nonzero result is ambiguous. Observe but ALWAYS re-raise so the
   # transaction engine rolls back this attempted operation too.
   try:observed=self.readback(n,check)
   except Exception as read_exc:observed='unknown: '+str(read_exc)
   raise RuntimeError('Ambiguous operation result; readback='+str(observed)) from exc
  if not self.readback(n,check):raise RuntimeError('Mutation readback mismatch')
 def readback(self,n,check):
  link=self.identity(n);kind,key,expected=check
  if kind=='link':return key in link.get('flags',[])
  if kind=='nm':return self.run(['nmcli','-g',key,'device','show',n]).strip()==expected
  if kind=='sysctl':return self.run(['sysctl','-n',key]).strip()==expected
  raise ValueError('Unknown readback')
