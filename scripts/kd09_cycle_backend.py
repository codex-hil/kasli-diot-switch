"""Cycle adapter composition with injected station I/O; no CLI/device discovery.
I/O owns shared leases and bounded commands/capture. No hardware admission here.
"""
import hashlib,json,sys
from pathlib import Path
from afxdp_sustained_plan import SUSTAINED_PAIRS
from kd09_sustained_contract import NATIVE_SHA
from kd09_cycle_transport import Transport
from kd09_cycle_proofs import validate as proof_review,recheck
from kd09_cycle_observation import validate as observations
from kd09_cycle_executor import execute
from plan_ekf_quiesce import NICS
from ekf_quiesce_transaction import durable_write
class Backend:
 def __init__(self,io,probe,directory,proofs,*,transport=None):
  self.io=io;self.probe=Path(probe);self.directory=Path(directory);self.proofs=proofs;self.transport=Transport() if transport is None else transport
  self.directory.mkdir(exist_ok=False);self.ready={};self.ack_receipts={}
 def now(self):return self.io.now()
 def cancelled(self):return self.io.cancelled()
 def preflight(self):
  self.io.assert_lease();self.io.policy()
  if hashlib.sha256(self.probe.read_bytes()).hexdigest()!=NATIVE_SHA:raise ValueError('Pinned single native required')
  self.proof=proof_review(self.proofs);durable_write(self.directory/'source-proofs.json',self.proof)
  for _,dst in SUSTAINED_PAIRS:
   row=self.io.inspect(dst)
   if any(row[k]!=0 for k in ('prog_id','drv_prog_id','skb_prog_id','hw_prog_id')):raise ValueError('Existing XDP left untouched')
 def start(self,src,dst):
  recheck(self.proof);row=self.io.inspect(dst)
  if any(row[k]!=0 for k in ('prog_id','drv_prog_id','skb_prog_id','hw_prog_id')):raise ValueError('XDP appeared before start')
  queue=self.proof['sources'][src]['queue']
  argv=[str(self.probe),'--execute',dst,str(queue),'35000','800000','1514',NICS[src][0]]
  durable_write(self.directory/('start-intent-'+dst+'.json'),dict(argv=argv,ifindex=row['ifindex']))
  r=self.transport.start(dst,argv,self.io.lease,row['ifindex'],self.now()+4_000_000_000);self.ready[dst]=r;return r
 def owners(self):
  rows={}
  for dst,r in self.ready.items():
   x=self.io.inspect(dst);owner=r['owned']
   if x['ifindex']!=self.transport.transcripts[dst].ifindex or {x[k] for k in ('prog_id','drv_prog_id','skb_prog_id','hw_prog_id') if x[k]}!={owner}:raise ValueError('Receiver attachment identity changed')
   rows[dst]=owner
  return rows
 def ack_owners(self,acknowledged):
  if not isinstance(acknowledged,set) or not acknowledged<=set(self.ready):raise ValueError('Unknown acknowledged receiver')
  rows={};states={};started=self.now();valid=False
  try:
   for dst,r in self.ready.items():
    x=self.io.inspect(dst);states[dst]=x;owner=r['owned'];ids={x[k] for k in ('prog_id','drv_prog_id','skb_prog_id','hw_prog_id') if x[k]}
    if x['ifindex']!=self.transport.transcripts[dst].ifindex:raise ValueError('ACK phase interface changed')
    if ids!={owner} and not (dst in acknowledged and not ids):raise ValueError('Pending owner lost or foreign ACK phase attachment')
    rows[dst]=owner
   valid=True;return rows
  finally:
   history=getattr(self,'ack_owner_history',[]);history.append(dict(acknowledged=sorted(acknowledged),started_ns=started,ended_ns=self.now(),states=states,valid=valid));self.ack_owner_history=history
   durable_write(self.directory/'ack-owner-checks.json',history)
 def baseline(self):
  self.before=self.io.capture('baseline',6_000_000_000,self.owners());durable_write(self.directory/'baseline.json',self.before)
 def generate(self,admission):
  recheck(self.proof);self.io.policy()
  if self.now()+admission['generator_timeout_ns']>admission['latest_generator_end_ns']:raise ValueError('Policy/proof overhead exhausted generator reserve')
  path=self.directory/'generator.json'
  argv=[sys.executable,str(self.io.scripts/'panel_pktgen_calibrate.py'),'--execute','--profile','max-80k-10s','--mode','cycle','--src','enp23s0','--dst','enp21s0','--count','800000','--size','1514','--pps','80000','--lock-fd','0','--output',str(path)]
  self.io.tool(argv,admission['generator_timeout_ns']);return json.loads(path.read_text())
 def wait_finished(self,ends):
  for dst in sorted(ends,key=ends.get):self.transport.finished(dst)
 def final_snapshot(self,budget):
  self.after=self.io.capture('final',budget,self.owners());durable_write(self.directory/'final.json',self.after);return self.after
 def validate_attached(self,final):
  bank={s:self.proof['sources'][s]['source_bank'] for s,_ in SUSTAINED_PAIRS}
  r=observations(bytes.fromhex(self.before['raw_hex']),bytes.fromhex(final['raw_hex']),self.before['nic'],final['nic'],self.owners(),{d:r['deadline_ns'] for d,r in self.ready.items()},bank)
  durable_write(self.directory/'attached-validation.json',r);return r['accounting']
 def ack(self,dst,owner):
  now=self.now();self.transport.ack(dst,owner,now);self.ack_receipts[dst]=dict(owner=owner,now_ns=now);durable_write(self.directory/'acks.json',self.ack_receipts)
 def results(self):return {src:self.transport.result(dst,self.now()+3_000_000_000) for src,dst in SUSTAINED_PAIRS}
 def cancel_attempt(self,dst):return self.transport.cancel_attempt(dst)
 def verify_cleanup(self):return self.io.verify_cleanup()
 def save(self,result):
  durable_write(self.directory/'receiver-lines.json',self.transport.lines)
  durable_write(self.directory/'receiver-returncodes.json',getattr(self.transport,'returncodes',{}))
  durable_write(self.directory/'cycle-result.json',result)
 def run(self):return execute(self)
