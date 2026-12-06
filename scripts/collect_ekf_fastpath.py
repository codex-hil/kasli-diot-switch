#!/usr/bin/env python3
"""Read-only AF_XDP/VFIO prerequisites. No loading, binding, XDP attach or traffic."""
import argparse,fcntl,json,os,platform,shutil,subprocess
from pathlib import Path
NAMES=('enp21s0','enp23s0','enp25s0')
def read(p):
 try:return p.read_text().strip()
 except OSError:return None
def cmd(args):
 if not shutil.which(args[0]):return {'available':False}
 try:
  r=subprocess.run(args,capture_output=True,text=True,timeout=10)
  return {'rc':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
 except subprocess.TimeoutExpired:return {'timeout':True}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--lock-fd',type=int);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 if not a.execute:print('Dry run: read-only prerequisites; no host/device access');return
 assert a.lock_fd is not None and os.readlink(f'/proc/self/fd/{a.lock_fd}')=='/home/codex-hil/.cache/kasli-diot-usb1-1.lock'
 fcntl.flock(a.lock_fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 kernel=platform.release();config=read(Path('/boot')/('config-'+kernel))
 j={'status':'PREREQUISITES_ONLY_NO_RUNTIME_ZERO_COPY_OR_THROUGHPUT_PROOF','kernel':kernel,'kernel_config':None,'tools':{},'libraries':{},'interfaces':{},'route':cmd(['ip','-j','route','show','default'])}
 if config:j['kernel_config']=[x for x in config.splitlines() if any(x.startswith('CONFIG_'+k+'=') for k in ['XDP_SOCKETS','BPF','BPF_SYSCALL','BPF_JIT','VFIO','VFIO_PCI','IOMMU_SUPPORT'])]
 for tool in ['gcc','pkg-config','bpftool','xdp-loader','xdp-bench','dpdk-testpmd','dpdk-devbind.py']:j['tools'][tool]=shutil.which(tool)
 for lib in ['libxdp','libbpf','libdpdk']:j['libraries'][lib]=cmd(['pkg-config','--modversion',lib])
 for name in NAMES:
  dev=(Path('/sys/class/net')/name/'device').resolve();group=dev/'iommu_group';members=[]
  if group.exists():
   for m in sorted((group/'devices').iterdir()):members.append({'pci':m.name,'driver':str((m/'driver').resolve()) if (m/'driver').exists() else None,'netdevs':sorted(x.name for x in (m/'net').iterdir()) if (m/'net').exists() else []})
  j['interfaces'][name]={'pci':dev.name,'driver':str((dev/'driver').resolve()),'vendor':read(dev/'vendor'),'device':read(dev/'device'),'iommu_group':str(group.resolve()) if group.exists() else None,'iommu_members':members,'link':cmd(['ip','-j','-d','link','show','dev',name]),'driver_info':cmd(['ethtool','-i',name])}
 a.output.write_text(json.dumps(j,indent=2)+'\n');print(json.dumps({k:v for k,v in j.items() if k!='interfaces'},indent=2))
if __name__=='__main__':main()
