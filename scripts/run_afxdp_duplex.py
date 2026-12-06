#!/usr/bin/env python3
"""Explicit bounded sanity duplex. No NetworkManager or FPGA writes."""
import argparse,fcntl,hashlib,json,os,signal,sys,time
from pathlib import Path
from afxdp_group_executor import execute_group
from afxdp_load_profiles import profile_values
from afxdp_generator_budget import generator_budget
from afxdp_group_snapshot import acquire_phase
from afxdp_rx_processes import Receivers,watch_group_command
from ekf_static_review import capture_static,compare_static
from plan_ekf_quiesce import NICS
from run_afxdp_probe import watch
from afxdp_background_review import review,generator_check
PAIRS=(('enp23s0','enp21s0'),('enp21s0','enp23s0'))
# Historical independent single-source calibrations; fresh identity checked below.
BANKS={'enp23s0':2,'enp21s0':0}
def verify_source_proof(directory,probe_hash,source,destination,bank):
 directory=Path(directory)
 def load(name):return json.loads((directory/name).read_text())
 summary=load('summary.json');receiver=load('receiver.json');generator=load('generator.json')
 if summary.get('status')!='PASS_BACKGROUND_RX_TRIAL' or summary.get('static_policy_review',{}).get('status')!='PASS_OBSERVED_STATIC_POLICY' or any(summary.get(k) is not True for k in ('independent_xdp_empty','independent_pcs_ready','pktgen_absent_after')):raise ValueError('Reverse proof trial/static/cleanup did not pass')
 generator_check(generator,source,destination,1000,60,1000)
 checked=review(receiver,1000,bank)
 if checked!=summary.get('background_review'):raise ValueError('Reverse proof raw review mismatch')
 entries=[line.split(maxsplit=1) for line in (directory.parent/'hashes.txt').read_text().splitlines()]
 pins=[h for h,name in entries if name=='afxdp_rx_probe']
 if pins!=[probe_hash]:raise ValueError('Reverse proof native probe pin mismatch')
 return dict(status='PASS_REPLAYED_CURRENT_SOURCE_PROOF',directory=str(directory),source=source,source_bank=bank)

def verify_reverse_proof(directory,probe_hash):
 result=verify_source_proof(directory,probe_hash,'enp21s0','enp23s0',0);result['status']='PASS_REPLAYED_CURRENT_REVERSE_PROOF';return result

DUPLEX_PROFILES=('sanity','min-10k','mid-10k','max-10k','min-50k','mid-50k','max-50k','min-80k','mid-80k','max-80k')
def duplex_values(profile):
 if profile not in DUPLEX_PROFILES:raise ValueError('Duplex profile not admitted')
 return profile_values(profile)

class LiveOps:
 def __init__(self,probe,directory,lease,cancelled,*,watch_fn=watch,group_watch=watch_group_command,static_capture=capture_static,profile='sanity',fpga_version=2):
  if type(fpga_version) is not int or fpga_version not in (2,3,4,7):raise ValueError('Unsupported FPGA protocol')
  self.fpga_version=fpga_version
  self.probe=str(probe);self.directory=Path(directory);self.lease=lease;self.cancelled=cancelled;self.base=Path(__file__).resolve().parent;self.watch=watch_fn;self.group_watch=group_watch;self.static_capture=static_capture;self.baseline=None;self.ready_index=0;self.values=duplex_values(profile);self.pairs=PAIRS;self.banks=BANKS;self.mode='duplex'
 def save(self,name,value):(self.directory/name).write_text(json.dumps(value,indent=2)+'\n')
 def tool(self,args,timeout=8):
  r=self.watch(args,self.lease,timeout)
  if r['rc'] or r['timeout'] or r['interrupted']:raise RuntimeError('Tool failed: '+str(args))
  return r['output']
 def inspect(self,n):
  if n not in {p[1] for p in self.pairs}:raise ValueError('Duplex NIC required')
  r=json.loads(self.tool([self.probe,'--inspect',n]));keys=('prog_id','drv_prog_id','skb_prog_id','hw_prog_id')
  if type(r.get('ifindex')) is not int or r['ifindex']<=0 or any(type(r.get(k)) is not int or r[k]<0 for k in keys):raise ValueError('Invalid XDP inspection')
  return r
 def preflight(self,pairs,values):
  if tuple(pairs)!=self.pairs or values!=self.values:raise ValueError('Duplex profile tuple mismatch')
  if not self.pktgen_absent():raise RuntimeError('Existing pktgen left untouched')
  self.baseline=self.static_capture(self.watch,self.base,self.directory,'policy-before',self.lease)
  inv,nm,hashes=self.baseline
  if compare_static(inv,inv,nm,nm,hashes,hashes)['status']!='PASS_OBSERVED_STATIC_POLICY':raise RuntimeError('Static identity preflight failed')
  xdp={n:self.inspect(n) for n in sorted({p[1] for p in pairs})}
  if not self.final_ready():raise RuntimeError('Initial PCS admission failed')
  result=dict(bank_map=self.banks,xdp=xdp);self.save('preflight.json',result);return result
 def command(self,src,dst,values):
  if (src,dst) not in self.pairs or values!=self.values:raise ValueError('Dedicated duplex pair required')
  return ([self.probe,'--execute',dst,'2','15000',str(values['count']),str(values['size']),NICS[src][0]],self.lease,os.environ.copy())
 def monitored(self,group):
  def run(args,lease,timeout,**kwargs):
   return self.group_watch(group,args,lease,timeout,cancelled=lambda:self.cancelled() or kwargs.get('stop',lambda:False)())
  return run
 def snapshot(self,group,barrier,phase):
  return acquire_phase(barrier,self.monitored(group),self.lease,self.directory,phase,group.attached,cancelled=self.cancelled,version=self.fpga_version)
 def generation_budget(self,group):
  return generator_budget(self.mode,[m['deadline_ns'] for m in group.members.values()],time.monotonic_ns())
 def generate(self,group,pairs,values):
  if tuple(pairs)!=self.pairs or values!=self.values:raise ValueError('Generator topology/profile mismatch')
  budget=self.generation_budget(group);self.save('generator-budget.json',budget)
  path=self.directory/'generator.json';args=[sys.executable,str(self.base/'panel_pktgen_calibrate.py'),'--execute','--mode',self.mode,'--src',pairs[0][0],'--dst',pairs[0][1],'--count',str(values['count']),'--size',str(values['size']),'--pps',str(values['pps']),'--lock-fd','0','--output',str(path)]
  args+=getattr(self,'generator_extra_args',[])
  start=time.monotonic_ns();r=self.group_watch(group,args,self.lease,budget['command_timeout_s'],cancelled=self.cancelled,grace=12);r.update(host_watch_started_ns=start,host_watch_finished_ns=time.monotonic_ns(),command_budget=budget);self.save('generator-watch.json',r)
  if r['rc'] or r['timeout'] or r['interrupted']:raise RuntimeError('Owned generator failed/interrupted')
  return json.loads(path.read_text())
 def detach(self,n,owner):
  # C helper independently compares current-ID/name and uses atomic old_prog_fd.
  self.tool([self.probe,'--cleanup',n,str(owner)])
 def final_ready(self):
  self.ready_index+=1;path=self.directory/('pcs-ready-'+str(self.ready_index)+'.json');self.tool([sys.executable,str(self.base/'wait_panel_ready.py'),'--lock-fd','0','--output',str(path),'--version',str(self.fpga_version)],45)
  return json.loads(path.read_text()).get('status')=='PASS_FRESH_READY_WINDOW'
 def final_policy(self,before):
  after=self.static_capture(self.watch,self.base,self.directory,'policy-after',self.lease)
  inv,nm,hashes=self.baseline;ainv,anm,ahashes=after
  r=compare_static(inv,ainv,nm,anm,hashes,ahashes);self.save('static-policy-review.json',r)
  return r['status']=='PASS_OBSERVED_STATIC_POLICY'
 def pktgen_absent(self):return not Path('/proc/net/pktgen').exists()
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--profile',choices=DUPLEX_PROFILES,default='sanity');p.add_argument('--probe',type=Path,required=True);p.add_argument('--probe-sha256',required=True);p.add_argument('--directory',type=Path,required=True);p.add_argument('--reverse-proof-directory',type=Path);p.add_argument('--lock-fd',type=int);p.add_argument('--fpga-version',type=int,choices=(2,3,4),default=2);a=p.parse_args()
 if not a.execute:print('Dry run: bounded duplex profile '+a.profile+'; no device access');return 0
 if os.geteuid()!=0 or a.lock_fd is None or os.readlink('/proc/self/fd/'+str(a.lock_fd))!='/home/codex-hil/.cache/kasli-diot-usb1-1.lock':p.error('Root and exact inherited shared lease required')
 fcntl.flock(a.lock_fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 probe=a.probe.resolve(strict=True)
 if hashlib.sha256(probe.read_bytes()).hexdigest()!=a.probe_sha256:p.error('Pinned probe hash mismatch')
 if a.reverse_proof_directory is None:p.error('A separate current reverse-source sanity proof is required before duplex')
 proof=verify_reverse_proof(a.reverse_proof_directory,a.probe_sha256)
 a.directory.mkdir(exist_ok=False);cancel=[False];handlers={s:signal.signal(s,lambda *_:cancel.__setitem__(0,True)) for s in (signal.SIGINT,signal.SIGTERM)}
 group=Receivers()
 try:
  ops=LiveOps(probe,a.directory,a.lock_fd,lambda:cancel[0],profile=a.profile,fpga_version=a.fpga_version);result=execute_group(ops,group,PAIRS,profile=a.profile,cancelled=lambda:cancel[0]);result['probe_sha256']=a.probe_sha256;result['reverse_mapping_proof']=proof
  (a.directory/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
 finally:
  group.close()
  for s,h in handlers.items():signal.signal(s,h)
 return 0 if result['status']=='PASS_GROUP_RX_TRIAL' else 3 if result['status']=='FAIL_GROUP_CLEANUP_RETAIN_LEASES' else 1
if __name__=='__main__':raise SystemExit(main())
