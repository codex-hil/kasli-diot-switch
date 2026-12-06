"""Closed finite60B stage; no CLI/HW admission until separate deployment freeze."""
import hashlib,json
from pathlib import Path
from afxdp_fanin_live import LiveBackend
from kd09_single_live import SingleBackend
from kd09_quiesced_single import QuiescedSingle
from kd09_sustained_contract import plan
PROFILE='kd09-single-60b-100k-80k'
PINS={'audit.json':'cabdff5933f66382e640ea72322fc6a5221b2892c1f0d6a33033a0b41604ca2b','result_hashes.json':'66270011ab700d51fa7c2837cc70212e38affa0781e6e6177d2f6c4e3025d888'}
def prerequisite(directory):
 p=Path(directory)
 for n,h in PINS.items():
  if hashlib.sha256((p/n).read_bytes()).hexdigest()!=h:raise ValueError('ChangedcyclicV3 prerequisite')
 for n,h in json.loads((p/'result_hashes.json').read_text()).items():
  if hashlib.sha256((p/'results'/n).read_bytes()).hexdigest()!=h:raise ValueError('Changed rawcyclicV3 prerequisite')
 a=json.loads((p/'audit.json').read_text())
 if a['status']!='PASS_REPLAYED_CYCLE2400000_SETTLING_ACK_PHASE_V3_CONFIGURATION_RESTORED' or a['leases_released'] is not True or a['trial']['accounting']['unique']!=2400000:raise ValueError('Qualifiedcycle prerequisite missing')
 return dict(status='PINNED_CYCLE_V3_REVIEWED',pins=PINS)
class ShortBackend(SingleBackend):
 def __init__(self,p,probe,directory,lease_fd,proof,first):
  prerequisite(first)
  if p!=plan(PROFILE,reviewed_1s=True):raise ValueError('Closed100k60B80k profile required')
  LiveBackend.__init__(self,p,probe,directory,lease_fd,{p['source']:Path(proof)},uart_version=9);self.native_lines=[]
class ShortStage(QuiescedSingle):
 def __init__(self,collector,root,first):
  self.first=Path(first);prerequisite(first);super().__init__(collector,root)
 def profile(self):prerequisite(self.first);return plan(PROFILE,reviewed_1s=True)
 def backend(self,p,probe,directory,proof):return ShortBackend(p,probe,directory,self.c.lease,proof,self.first)
