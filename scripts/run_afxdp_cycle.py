#!/usr/bin/env python3
"""Bounded three-port cycle load steps; independent mapping proofs required."""
import argparse,fcntl,hashlib,json,os,signal,time
from pathlib import Path
from run_afxdp_duplex import LiveOps,verify_reverse_proof,verify_source_proof
from afxdp_rx_processes import Receivers
from afxdp_group_executor import execute_group
from afxdp_group_snapshot import acquire_phase
from afxdp_sustained_plan import PROFILE,sustained_values,admit_generation
PAIRS=(('enp23s0','enp21s0'),('enp21s0','enp25s0'),('enp25s0','enp23s0'))
BANKS={'enp23s0':2,'enp21s0':0,'enp25s0':1}
CYCLE_PROFILES=('sanity','min-10k','mid-10k','max-10k','min-50k','mid-50k','max-50k','min-80k','mid-80k','max-80k')
def queue_map_checked(value=None):
 result={n:2 for n in BANKS} if value is None else dict(value)
 if set(result)!=set(BANKS) or any(type(q) is not int or q not in range(4) for q in result.values()):raise ValueError('Exactly three dedicated RX queues0..3 required')
 return result
class CycleOps(LiveOps):
 def __init__(self,*args,**kwargs):
  self.queue_map=queue_map_checked(kwargs.pop('queue_map',None))
  if kwargs.get('profile','sanity') not in CYCLE_PROFILES:raise ValueError('Cycle profile not admitted')
  super().__init__(*args,**kwargs);self.pairs=PAIRS;self.banks=BANKS;self.mode='cycle'
 # Cycle only: allow a fourth complete settling window within a bounded20s RX.
 def command(self,src,dst,values):
  command,lease,env=super().command(src,dst,values);command[3]=str(self.queue_map[dst]);command[4]='20000';return command,lease,env
 def snapshot(self,group,barrier,phase):
  return acquire_phase(barrier,self.monitored(group),self.lease,self.directory,phase,group.attached,cancelled=self.cancelled,baseline_windows=4,version=self.fpga_version)
class SustainedOps(CycleOps):
 def __init__(self,*args,**kwargs):
  if any(q not in (1,2) for q in queue_map_checked(kwargs.get('queue_map')).values()):raise ValueError('Sustained native contract requires queue1 or2')
  if kwargs.pop('profile',PROFILE)!=PROFILE:raise ValueError('Closed sustained profile required')
  super().__init__(*args,profile='sanity',**kwargs);self.values=sustained_values();self.generator_extra_args=['--profile',PROFILE]
 def command(self,src,dst,values):
  command,lease,env=super().command(src,dst,values);command[4]='35000';return command,lease,env
 def snapshot(self,group,barrier,phase):
  return acquire_phase(barrier,self.monitored(group),self.lease,self.directory,phase,group.attached,cancelled=self.cancelled,baseline_windows=4,baseline_reserve_s=13,version=self.fpga_version)
 def generation_budget(self,group):
  return admit_generation([m['deadline_ns'] for m in group.members.values()],time.monotonic_ns())
def verify_kd07_cycle_proofs(directories,pin,queues):
 from afxdp_fanin_live import source_proof,SINGLE_PIN
 if pin!=SINGLE_PIN:raise ValueError('KD07 cycle requires reviewed native pin')
 queues=queue_map_checked(queues)
 if set(directories)!=set(PAIRS):raise ValueError('Three fresh directional proofs required')
 reports=[]
 for src,dst in PAIRS:
  q=source_proof(directories[(src,dst)],src,dst,7)
  if q!=queues[dst]:raise ValueError('Proven destination queue differs from cycle')
  reports.append(dict(source=src,destination=dst,source_bank=BANKS[src],queue=q,directory=str(directories[(src,dst)])))
 return reports

def verify_third_proof(directory,pin):return verify_source_proof(directory,pin,'enp25s0','enp23s0',1)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--queue-map',type=json.loads);p.add_argument('--profile',choices=CYCLE_PROFILES+(PROFILE,),default='sanity');p.add_argument('--probe',type=Path,required=True);p.add_argument('--probe-sha256',required=True);p.add_argument('--directory',type=Path,required=True);p.add_argument('--forward-proof-directory',type=Path);p.add_argument('--reverse-proof-directory',type=Path);p.add_argument('--third-proof-directory',type=Path);p.add_argument('--lock-fd',type=int);p.add_argument('--fpga-version',type=int,choices=(2,3,4,7),default=2);a=p.parse_args()
 if not a.execute:print('Dry run: three-port finite cycle, no device access');return 0
 if os.geteuid()!=0 or a.lock_fd is None or os.readlink('/proc/self/fd/'+str(a.lock_fd))!='/home/codex-hil/.cache/kasli-diot-usb1-1.lock':p.error('Root and exact inherited shared lease required')
 fcntl.flock(a.lock_fd,fcntl.LOCK_EX|fcntl.LOCK_NB);probe=a.probe.resolve(strict=True)
 if hashlib.sha256(probe.read_bytes()).hexdigest()!=a.probe_sha256:p.error('Pinned probe hash mismatch')
 if a.reverse_proof_directory is None or a.third_proof_directory is None:p.error('Current reverse and third-source proofs required')
 if a.fpga_version==7:
  if a.forward_proof_directory is None:p.error('KD07 requires all three fresh directional proofs')
  proofs=verify_kd07_cycle_proofs(dict(zip(PAIRS,(a.forward_proof_directory,a.reverse_proof_directory,a.third_proof_directory))),a.probe_sha256,a.queue_map)
 else:proofs=[verify_reverse_proof(a.reverse_proof_directory,a.probe_sha256),verify_third_proof(a.third_proof_directory,a.probe_sha256)]
 a.directory.mkdir(exist_ok=False);cancel=[False];handlers={s:signal.signal(s,lambda *_:cancel.__setitem__(0,True)) for s in (signal.SIGINT,signal.SIGTERM)};group=Receivers()
 try:
  ops=(SustainedOps if a.profile==PROFILE else CycleOps)(probe,a.directory,a.lock_fd,lambda:cancel[0],profile=a.profile,queue_map=a.queue_map,fpga_version=a.fpga_version);result=execute_group(ops,group,PAIRS,a.profile,cancelled=lambda:cancel[0]);result.update(probe_sha256=a.probe_sha256,mapping_proofs=proofs,rx_queue_map=ops.queue_map)
  (a.directory/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
 finally:
  group.close()
  for s,h in handlers.items():signal.signal(s,h)
 return 0 if result['status']=='PASS_GROUP_RX_TRIAL' else 3 if result['status']=='FAIL_GROUP_CLEANUP_RETAIN_LEASES' else 1
if __name__=='__main__':raise SystemExit(main())
