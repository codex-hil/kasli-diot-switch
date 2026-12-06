"""Closed finite512B stage; no CLI/HW admission until separate deployment freeze."""
import hashlib,json
from pathlib import Path
from afxdp_fanin_live import LiveBackend
from kd09_single_live import SingleBackend
from kd09_quiesced_single import QuiescedSingle
from kd09_sustained_contract import plan
PROFILE='kd09-single-512b-100k-80k'
PINS={'audit.json':'a5c005ca0c04fc0cda93f163c37ce3d3c292fcbe8864eebd6a66bbb937e2b8a2','result_hashes.json':'70c830ecb34fa344b853c845f0915a668b5223cb30c6fe53684bce82682358b0'}
def prerequisite(directory):
 p=Path(directory)
 for n,h in PINS.items():
  if hashlib.sha256((p/n).read_bytes()).hexdigest()!=h:raise ValueError('Changed60B prerequisite')
 for n,h in json.loads((p/'result_hashes.json').read_text()).items():
  if hashlib.sha256((p/'results'/n).read_bytes()).hexdigest()!=h:raise ValueError('Changed raw60B prerequisite')
 a=json.loads((p/'audit.json').read_text())
 if a['status']!='PASS_REPLAYED_SHORT60_V2_CONFIGURATION_RESTORED' or a['leases_released'] is not True or a['trial']['count']!=100000:raise ValueError('Qualified60B prerequisite missing')
 return dict(status='PINNED_SHORT60_V2_REVIEWED',pins=PINS)
class MediumBackend(SingleBackend):
 def __init__(self,p,probe,directory,lease_fd,proof,first):
  prerequisite(first)
  if p!=plan(PROFILE,reviewed_1s=True):raise ValueError('Closed100k512B80k profile required')
  LiveBackend.__init__(self,p,probe,directory,lease_fd,{p['source']:Path(proof)},uart_version=9);self.native_lines=[]
class MediumStage(QuiescedSingle):
 def __init__(self,collector,root,first):
  self.first=Path(first);prerequisite(first);super().__init__(collector,root)
 def profile(self):prerequisite(self.first);return plan(PROFILE,reviewed_1s=True)
 def backend(self,p,probe,directory,proof):return MediumBackend(p,probe,directory,self.c.lease,proof,self.first)
