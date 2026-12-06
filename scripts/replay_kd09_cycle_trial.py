"""Independent offline reconstruction of successful cycle trial, not wholefixture."""
import json
from pathlib import Path
from afxdp_sustained_plan import SUSTAINED_PAIRS
from kd09_single_transcript import Transcript
from kd09_sustained_contract import plan
from kd09_cycle_deadlines import admit,admit_final
from kd09_cycle_accounting import generator,conservation
from kd09_cycle_observation import validate

def replay(directory):
 p=Path(directory);load=lambda n:json.loads((p/n).read_text())
 r=load('cycle-result.json')
 if r['status']!='PASS_OFFLINE_CYCLE_LIFECYCLE_ACCOUNTING' or r['retain_leases'] is not False:raise ValueError('Successful cleaned cycle receipt required')
 a=r['admission'];ends=a['receive_deadlines'];owners=a['owners'];first=min(ends.values())
 if a!=admit(ends,first-13300000000,owners):raise ValueError('Changed admission receipt')
 gen=r['generator'];command=gen['command_elapsed_ns']
 if generator(load('generator.json'),0,command)!=gen:raise ValueError('Generator replay mismatch')
 before,after=load('baseline.json'),load('final.json');proof=load('source-proofs.json')
 bank={s:proof['sources'][s]['source_bank'] for s,_ in SUSTAINED_PAIRS}
 obs=validate(bytes.fromhex(before['raw_hex']),bytes.fromhex(after['raw_hex']),before['nic'],after['nic'],owners,ends,bank)
 if obs!=load('attached-validation.json'):raise ValueError('Attached raw replay mismatch')
 if after['ended_ns']-after['started_ns']>6000000000:raise ValueError('Shared final capture budget exceeded')
 admit_final(a,after['started_ns'],owners)
 lines=load('receiver-lines.json');acks=load('acks.json');codes=load('receiver-returncodes.json');seq={}
 if set(lines)!=set(owners) or set(acks)!=set(owners) or set(codes)!=set(owners):raise ValueError('Complete3native receipts required')
 for src,dst in SUSTAINED_PAIRS:
  t=Transcript(plan('kd09-single-800k-80k-10s',reviewed_1s=True),before['nic'][dst]['ifindex'])
  for line in lines[dst][:4]:t.feed(line)
  if t.owned!=owners[dst] or t.deadline!=ends[dst] or acks[dst]['now_ns']<after['ended_ns']:raise ValueError('Native owner/deadline/final-beforeACK mismatch')
  t.ack(observed_owner=acks[dst]['owner'],now_ns=acks[dst]['now_ns'])
  for line in lines[dst][4:]:t.feed(line)
  seq[src]=t.finish(codes[dst])
 result=conservation(seq,**obs['accounting'])
 if result!=r['accounting']:raise ValueError('Cycle conservation mismatch')
 return dict(status='PASS_OFFLINE_CYCLE_TRIAL_REPLAY_REQUIRES_SEPARATE_FIXTURE_PROOFS_CLEANUP',accounting=result)
