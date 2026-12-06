"""Closed1s20k stage inside separately qualified fixture window. No CLI.
Source proof/calibration traffic explicitly precedes settled trial baseline.
"""
import hashlib,json,shutil,sys,time
from run_afxdp_probe import watch
from ekf_quiesce_transaction import durable_write
from afxdp_trial_checks import nic_stats
from afxdp_background_review import generator_check
from afxdp_fanin_live import source_proof
from kd09_single_live import SingleBackend
from kd09_single_executor import execute
from kd09_sustained_contract import plan,NATIVE_SHA
from kd09_quiet_observer import QuietObserver
class QuiescedSingle:
 def __init__(self,collector,root):self.c=collector;self.root=root
 def tool(self,args,timeout):
  if timeout==90:
   if len(args)<2 or args[1]!=str(self.c.base/'run_afxdp_single.py'):raise ValueError('Only reviewed sourceproof may use90s outerbudget')
   self.c.check_lease();start=time.monotonic_ns();r=watch(args,self.c.lease,90,grace=2)
   durable_write(self.c.directory/'source-proof-command.json',dict(argv=args,started_ns=start,ended_ns=time.monotonic_ns(),result=r))
  else:r=self.c.bounded(args,self.c.lease,timeout)
  if r['rc'] or r['timeout'] or r['interrupted']:raise RuntimeError('Quiescedsource/trial tool failed')
  return r['output']
 def profile(self):return plan('kd09-single-1s-20k')
 def backend(self,p,probe,directory,proof):return SingleBackend(p,probe,directory,self.c.lease,proof)
 def run(self):
  QuietObserver(self.c).policy()
  p=self.profile();probe=self.root/'afxdp_rx_probe'
  if hashlib.sha256(probe.read_bytes()).hexdigest()!=NATIVE_SHA:raise ValueError('Pinned native required')
  stage=self.c.directory/'single-stage';stage.mkdir(exist_ok=False);shutil.copy2(self.root/'hashes.txt',stage/'hashes.txt')
  src,dst=p['source'],p['destination'];path=stage/'rss.json'
  before=nic_stats(self.tool(['ethtool','-S',dst],5))
  self.tool([sys.executable,str(self.c.base/'panel_pktgen_calibrate.py'),'--execute','--mode','single','--src',src,'--dst',dst,'--count','1000','--size','60','--pps','1000','--lock-fd','0','--output',str(path)],15)
  generator_check(json.loads(path.read_text()),src,dst,1000,60,1000)
  after=nic_stats(self.tool(['ethtool','-S',dst],5));delta={q:after[f'rx_queue_{q}_packets']-before[f'rx_queue_{q}_packets'] for q in range(4)};candidates=[q for q,v in delta.items() if v>=1000]
  if len(candidates)!=1 or candidates[0] not in (1,2) or any(v<0 for v in delta.values()):raise ValueError('Qualifiedqueue unavailable; noRSS tuning')
  queue=candidates[0];proof=stage/'proof-enp23s0'
  self.tool([sys.executable,str(self.c.base/'run_afxdp_single.py'),'--fpga-version','9','--execute','--stable-snapshots','--background-review','--queue',str(queue),'--source-fpga-bank','2','--src',src,'--dst',dst,'--count','1000','--size','60','--pps','1000','--probe',str(probe),'--directory',str(proof),'--lock-fd','0'],90)
  if source_proof(proof,src,dst,9)!=queue:raise ValueError('Source proof mismatch')
  QuietObserver(self.c).policy()
  backend=self.backend(p,probe,stage/'trial',proof);r=execute(p,backend)
  return {'pass':True,'traffic_generated':True,'profile':p['profile'],'count':p['count'],'calibration_frames':1000,'proof_frames':1000,'result':r}
