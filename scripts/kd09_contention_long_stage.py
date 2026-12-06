"""Explicit three-pair calibration/proof collection and cycle adapter wiring.
No CLI; a separately qualified V2 runner must retain all station/board leases.
"""
import hashlib,json,shutil,sys
from pathlib import Path
from afxdp_fanin_live import BANKS,source_proof
SUSTAINED_PAIRS=(('enp23s0','enp21s0'),('enp25s0','enp21s0'))
from afxdp_trial_checks import nic_stats
from afxdp_background_review import generator_check
from kd09_quiesced_single import QuiescedSingle
from kd09_quiet_observer import QuietObserver
from kd09_sustained_contract import NATIVE_SHA
from kd09_contention_station import StationIO
from kd09_contention_long_backend import Backend
from kd09_contention_long_executor import execute
from kd09_contention_long_generator import PROFILE
PINS={'audit.json':'80e0e4ae25a48de3e56fb81686827a845012095363be2405c1f234f085c6b1a7','result_hashes.json':'1f3d533217b903b06a929949414579897914c381c42cfab17451269af9f3ca3c'}
def prerequisite(directory):
 p=Path(directory)
 for n,h in PINS.items():
  if hashlib.sha256((p/n).read_bytes()).hexdigest()!=h:raise ValueError('Short-contention prerequisite changed')
 for n,h in json.loads((p/'result_hashes.json').read_text()).items():
  if hashlib.sha256((p/'results'/n).read_bytes()).hexdigest()!=h:raise ValueError('Short-contention raw prerequisite changed')
 a=json.loads((p/'audit.json').read_text())
 if a['status']!='PASS_REPLAYED_CONTENTION200000_PARSER_V2_CONFIGURATION_RESTORED' or a['leases_released'] is not True or a['trial']['accounting']['unique']+a['trial']['accounting']['missing']!=200000:raise ValueError('Short-contention physical qualification required')
 return dict(status='PINNED_SHORT_CONTENTION_V2_REVIEWED',pins=PINS)
class ContentionStage(QuiescedSingle):
 def __init__(self,collector,root,first,*,cancelled=lambda:False):
  super().__init__(collector,root);self.first=Path(first);self.cancelled=cancelled;prerequisite(first)
 def run(self):
  prerequisite(self.first);QuietObserver(self.c).policy();probe=self.root/'afxdp_rx_probe'
  if hashlib.sha256(probe.read_bytes()).hexdigest()!=NATIVE_SHA:raise ValueError('Pinned native required')
  stage=self.c.directory/'contention-stage';stage.mkdir(exist_ok=False);shutil.copy2(self.root/'hashes.txt',stage/'hashes.txt');proofs={}
  for src,dst in SUSTAINED_PAIRS:
   if self.cancelled():raise RuntimeError('Cancelled before source calibration')
   QuietObserver(self.c).policy();path=stage/('rss-'+src+'.json')
   before=nic_stats(self.tool(['ethtool','-S',dst],5))
   self.tool([sys.executable,str(self.c.base/'panel_pktgen_calibrate.py'),'--execute','--mode','single','--src',src,'--dst',dst,'--count','1000','--size','60','--pps','1000','--lock-fd','0','--output',str(path)],15)
   generator_check(json.loads(path.read_text()),src,dst,1000,60,1000)
   after=nic_stats(self.tool(['ethtool','-S',dst],5));delta={q:after[f'rx_queue_{q}_packets']-before[f'rx_queue_{q}_packets'] for q in range(4)};qs=[q for q,v in delta.items() if v>=1000]
   if len(qs)!=1 or qs[0] not in (1,2) or any(v<0 for v in delta.values()):raise ValueError('Source queue unavailable; noRSS tuning')
   proof=stage/('proof-'+src)
   self.tool([sys.executable,str(self.c.base/'run_afxdp_single.py'),'--fpga-version','9','--execute','--stable-snapshots','--background-review','--queue',str(qs[0]),'--source-fpga-bank',str(BANKS[src]),'--src',src,'--dst',dst,'--count','1000','--size','60','--pps','1000','--probe',str(probe),'--directory',str(proof),'--lock-fd','0'],90)
   (self.c.directory/'source-proof-command.json').rename(stage/('source-proof-command-'+src+'.json'))
   if source_proof(proof,src,dst,9)!=qs[0]:raise ValueError('Source proof queue mismatch')
   proofs[src]=proof
  QuietObserver(self.c).policy()
  io=StationIO(self.c,probe,cancelled=self.cancelled)
  b=Backend(io,self.root/'afxdp_rx_contention_long',proofs,stage/'trial')
  result=execute(b)
  result.update(profile=PROFILE,calibration_frames=2000,proof_frames=2000)
  from ekf_quiesce_transaction import durable_write
  durable_write(stage/'stage-result.json',result)
  return result
