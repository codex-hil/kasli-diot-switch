"""Explicit5s stage gated by immutable reviewed1s physical evidence. No CLI."""
import hashlib,json
from pathlib import Path
from afxdp_fanin_live import LiveBackend
from kd09_single_live import SingleBackend
from kd09_quiesced_single import QuiescedSingle
from kd09_sustained_contract import plan
FIRST_AUDIT='24b1e214466e5a2b60fb6ffc07333b115bad820731d827dabd5b60ec7608e7b7'
FIRST_RESULTS='94c3913766630cf3537c58a66fa3dc87f287a9385ee77040201a73dc30c6948a'
def review_first_stage(directory):
 p=Path(directory)
 for n,h in (('audit.json',FIRST_AUDIT),('result_hashes.json',FIRST_RESULTS)):
  if hashlib.sha256((p/n).read_bytes()).hexdigest()!=h:raise ValueError('Reviewed1s evidence pin mismatch')
 for n,h in json.loads((p/'result_hashes.json').read_text()).items():
  if hashlib.sha256((p/'results'/n).read_bytes()).hexdigest()!=h:raise ValueError('Changed1s raw evidence')
 a=json.loads((p/'audit.json').read_text())
 if a['status']!='PASS_REPLAYED_QUIESCED_SINGLE_1S_CONFIGURATION_DYNAMIC_REPORTED' or a['trial']['count']!=20000 or a['trial']['unattributed_ingress'] or a['rx_delta']!=[0,0,20000] or any(a['tx_delta']):raise ValueError('Qualified1s prerequisite missing')
 return dict(status='PINNED_FIRST_STAGE_REVIEWED',audit_sha256=FIRST_AUDIT,results_sha256=FIRST_RESULTS)
class FiveBackend(SingleBackend):
 def __init__(self,p,probe,directory,lease_fd,proof,first_stage):
  review_first_stage(first_stage)
  if p!=plan('kd09-single-5s-20k',reviewed_1s=True):raise ValueError('Closed5s100k profile required')
  LiveBackend.__init__(self,p,probe,directory,lease_fd,{p['source']:Path(proof)},uart_version=9);self.native_lines=[]
class FiveStage(QuiescedSingle):
 def __init__(self,collector,root,first_stage):
  self.first_stage=Path(first_stage);review_first_stage(self.first_stage);super().__init__(collector,root)
 def profile(self):
  review_first_stage(self.first_stage);return plan('kd09-single-5s-20k',reviewed_1s=True)
 def backend(self,p,probe,directory,proof):return FiveBackend(p,probe,directory,self.c.lease,proof,self.first_stage)
