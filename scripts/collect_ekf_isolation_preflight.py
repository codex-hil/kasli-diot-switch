#!/usr/bin/env python3
"""Read-only dedicated-NIC isolation preflight; never moves or reconfigures devices."""
import argparse,fcntl,json,os,shutil,subprocess
from pathlib import Path
NICS=('enp21s0','enp23s0','enp25s0')
def commands(name):
 if name not in NICS:raise ValueError('Not a dedicated NIC')
 return {'link':['ip','-j','-d','link','show','dev',name],
 'addresses':['ip','-j','address','show','dev',name],
 'routes4':['ip','-j','-4','route','show','table','all','dev',name],
 'routes6':['ip','-j','-6','route','show','table','all','dev',name],
 'qdisc':['tc','-j','qdisc','show','dev',name],
 'filter_ingress':['tc','-j','filter','show','dev',name,'ingress'],
 'filter_egress':['tc','-j','filter','show','dev',name,'egress'],
 'nm':['nmcli','-t','-f','GENERAL.DEVICE,GENERAL.STATE,GENERAL.CONNECTION,GENERAL.CON-UUID','device','show',name],
 'driver':['ethtool','-i',name]}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--lock-fd',type=int);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 if not a.execute:print('Dry run: read-only inventory, no namespace/device changes');return
 if a.lock_fd is None or os.readlink(f'/proc/self/fd/{a.lock_fd}')!='/home/codex-hil/.cache/kasli-diot-usb1-1.lock':p.error('Exact inherited boardlease required')
 fcntl.flock(a.lock_fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 def read(path):
  try:return Path(path).read_text().strip()
  except OSError as exc:return {'error':str(exc)}
 def run(args):
  try:
   r=subprocess.run(args,capture_output=True,text=True,timeout=4);return dict(rc=r.returncode,stdout=r.stdout,stderr=r.stderr)
  except (OSError,subprocess.TimeoutExpired) as exc:return dict(error=str(exc))
 result=dict(status='READ_ONLY_PREFLIGHT_REQUIRES_REVIEW',tools={n:shutil.which(n) for n in ('ip','tc','nmcli','ethtool','nsenter')},namespaces=run(['ip','netns','list']),ports={},mutation_performed=False)
 for name in NICS:
  sys=Path('/sys/class/net')/name
  result['ports'][name]=dict(commands={label:run(cmd) for label,cmd in commands(name).items()},sysfs={k:read(sys/k) for k in ('address','flags','mtu','carrier','operstate','ifindex')},master=os.path.realpath(sys/'master') if (sys/'master').exists() else None,device=os.path.realpath(sys/'device'),ipv6={k:read(Path('/proc/sys/net/ipv6/conf')/name/k) for k in ('disable_ipv6','autoconf','accept_ra')})
 result['scope']='Inventory only; missing/unknown service, address, route or queue state blocks later isolation admission'
 a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':main()
