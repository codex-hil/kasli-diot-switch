"""Explicit synthetic cycle built from edited archived single-source bytes."""
import json,tempfile,unittest
from pathlib import Path
from functools import reduce
from operator import xor
import test_kd09_cycle_observation as rawfixture
import test_kd09_cycle_accounting as genfixture
from afxdp_sustained_plan import SUSTAINED_PAIRS
from kd09_cycle_observation import validate
from kd09_cycle_accounting import generator,conservation
from kd09_cycle_deadlines import admit
from replay_kd09_cycle_trial import replay
class Replay(unittest.TestCase):
 def build(self,p):
  x=rawfixture.Observation().inputs();b=bytearray(x['after_raw'])
  for port in (0,1):
   at=34+72*port;b[at:at+8]=(int.from_bytes(b[at:at+8],'little')+800000).to_bytes(8,'little')
  b[-1]=reduce(xor,b[:-1],0);x['after_raw']=bytes(b);obs=validate(**x)
  save=lambda n,v:(p/n).write_text(json.dumps(v))
  save('baseline.json',dict(raw_hex=x['before_raw'].hex(),nic=x['before_nic'],started_ns=1,ended_ns=3000000001))
  save('final.json',dict(raw_hex=x['after_raw'].hex(),nic=x['after_nic'],started_ns=35000000000,ended_ns=40000000000))
  save('source-proofs.json',dict(sources={s:dict(source_bank=x['bank_map'][s]) for s,_ in SUSTAINED_PAIRS}))
  save('attached-validation.json',obs);g=genfixture.Accounting().record();save('generator.json',g)
  lines={};seq={};acks={};codes={}
  for s,d in SUSTAINED_PAIRS:
   q=dict(sequence_status='PASS_SEQUENCES',expected=800000,unique=800000,missing=0,duplicates=0,reordered=0,invalid_sequence=0,foreign=0,wrong_source=0,malformed_frames=0)
   f=dict(status='PASS_RX_PROBE',stage='pre_detach_snapshot',zero_copy=True,statistics_valid=True,cleanup_ok=True,packets=800000,bytes=800000*1514,malformed=0,rx_dropped=0,rx_invalid_descs=0,rx_ring_full=0)
   lines[d]=[f"OWNERSHIP_CANDIDATE {x['owners'][d]} {x['before_nic'][d]['ifindex']}",'RX_DEADLINE_NS 35000000000','READY_ZERO_COPY','RX_FINISHED_ATTACHED',json.dumps(q),json.dumps(f)]
   seq[s]={k:v for k,v in q.items() if k not in ('sequence_status','foreign')};acks[d]=dict(owner=x['owners'][d],now_ns=40000000000);codes[d]=0
  save('receiver-lines.json',lines);save('acks.json',acks);save('receiver-returncodes.json',codes)
  save('cycle-result.json',dict(status='PASS_OFFLINE_CYCLE_LIFECYCLE_ACCOUNTING',retain_leases=False,admission=admit(x['receive_deadlines'],1,x['owners']),generator=generator(g,1,11000000001),accounting=conservation(seq,**obs['accounting'])))
 def test_synthetic_positive_and_early_or_missing_ack(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t);self.build(p);self.assertEqual(replay(p)['accounting']['unique'],2400000)
   a=json.loads((p/'acks.json').read_text());next(iter(a.values()))['now_ns']=39999999999;(p/'acks.json').write_text(json.dumps(a))
   with self.assertRaises(ValueError):replay(p)
   (p/'acks.json').write_text('{}')
   with self.assertRaises(ValueError):replay(p)
if __name__=='__main__':unittest.main()
