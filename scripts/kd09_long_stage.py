"""Closed long stage; no CLI/HW admission until separate deployment freeze."""
import hashlib,json,sys
from pathlib import Path
from afxdp_fanin_live import LiveBackend
from kd09_single_live import SingleBackend
from kd09_quiesced_single import QuiescedSingle
from kd09_sustained_contract import plan
from kd09_generator_evidence import normalize
from kd09_long_generator_profile import PROFILE
PINS={'audit.json':'d74e3ce44e612979ee615f6bbe9d0a4010f412ed113f0bfdabf359bad2773cfd','result_hashes.json':'76ba24daf4230f28c8bb2a2ff5ae0c50294bd305b0e7d8dec8f86d0709e7fb50'}
def prerequisite(directory):
 p=Path(directory)
 for n,h in PINS.items():
  if hashlib.sha256((p/n).read_bytes()).hexdigest()!=h:raise ValueError('Changed100k80k prerequisite')
 for n,h in json.loads((p/'result_hashes.json').read_text()).items():
  if hashlib.sha256((p/'results'/n).read_bytes()).hexdigest()!=h:raise ValueError('Changed raw100k80k prerequisite')
 a=json.loads((p/'audit.json').read_text())
 if a['status']!='PASS_REPLAYED_80K_V2_CONFIGURATION_RESTORED' or a['leases_released'] is not True or a['trial']['count']!=100000 or a['rx_delta']!=[0,0,100000] or any(a['tx_delta']) or a['trial']['unattributed_ingress']:raise ValueError('Qualified100k80k prerequisite missing')
 return dict(status='PINNED_100K80K_V2_REVIEWED',pins=PINS)
class LongBackend(SingleBackend):
 def __init__(self,p,probe,directory,lease_fd,proof,first):
  prerequisite(first)
  if p!=plan(PROFILE,reviewed_1s=True):raise ValueError('Closed800k80k profile required')
  LiveBackend.__init__(self,p,probe,directory,lease_fd,{p['source']:Path(proof)},uart_version=9);self.native_lines=[]
 def generate(self,p,admission):
  if p!=self.p or not self.owner():raise ValueError('Owned long profile required')
  path=self.directory/'generator.json';start=self.now()
  self.tool([sys.executable,str(self.base/'panel_pktgen_calibrate.py'),'--execute','--profile',PROFILE,'--mode','single','--src',p['source'],'--dst',p['destination'],'--count',str(p['count']),'--size',str(p['size']),'--pps',str(p['requested_pps']),'--lock-fd','0','--output',str(path)],admission['generator_timeout_ns']/1e9)
  end=self.now();r=normalize(p,json.loads(path.read_text()),command_started_ns=start,command_ended_ns=end);self.save('generator-normalized.json',r);return r
class LongStage(QuiescedSingle):
 def __init__(self,collector,root,first):
  self.first=Path(first);prerequisite(first);super().__init__(collector,root)
 def profile(self):prerequisite(self.first);return plan(PROFILE,reviewed_1s=True)
 def backend(self,p,probe,directory,proof):return LongBackend(p,probe,directory,self.c.lease,proof,self.first)
