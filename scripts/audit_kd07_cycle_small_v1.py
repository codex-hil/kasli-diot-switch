#!/usr/bin/env python3
"""Replay frozen KD07 group trials; no hardware accesses or fresh-proof claim."""
import hashlib,json,re
from pathlib import Path
from afxdp_group_executor import generator_group_check
from afxdp_fanin_live import raw_window
from kd07_fanin_provider import diagnostics_delta
from afxdp_trial_checks import fpga_counters,nic_delta
from afxdp_background_review import review,review_sustained,generator_check
from run_afxdp_cycle import PAIRS,BANKS
from run_afxdp_probe import empty
from ekf_static_review import compare_static
P=Path(__file__).resolve().parents[1]/'evidence/kd07-cycle-small-v1-2026-10-24'
def load(p):return json.loads(p.read_text())
def audit():
 d=P/'deploy';o=P/'results';root=load(o/'summary.json')
 for line in (d/'hashes.txt').read_text().splitlines():
  h,n=line.split();assert hashlib.sha256((d/n).read_bytes()).hexdigest()==h,n
 assert root['programmed'] is False and root['final_pcs_ready'] and root['pktgen_absent_after']
 assert all(empty(v) for v in root['final_xdp'].values())
 assert root['candidate_sha256']=='dc7258d81740495b85fd806385ac3e75ff616e17ab6d6c56eb05d74b7c9af32a'
 for name,(src,dst) in zip(('forward','reverse','third'),PAIRS):
  r=load(o/name/'receiver.json');s=load(o/name/'summary.json')
  assert s['status']=='PASS_BACKGROUND_RX_TRIAL'
  generator_check(load(o/name/'generator.json'),src,dst,1000,60,1000)
  assert s['static_policy_review']['status']=='PASS_OBSERVED_STATIC_POLICY' and all(s[k] is True for k in ('independent_xdp_empty','independent_pcs_ready','pktgen_absent_after'))
  assert review(r,1000,BANKS[src])==s['background_review']
  for side in ('before','after'):raw_window(r['stable_snapshots'][side]['fpga'],7)
 reports={}
 for name,count,size,pps in [('cycle-sanity',1000,60,1000),('cycle-min-80k',80000,60,80000),('cycle-mid-80k',80000,512,80000)]:
  c=o/name;s=load(c/'summary.json')
  assert s['status']=='PASS_GROUP_RX_TRIAL' and s['cleanup_errors']==[]
  generator_group_check(s['generator'],PAIRS,dict(count=count,size=size,pps=pps))
  a,b=s['baseline_snapshot'],s['final_snapshot']
  diag=diagnostics_delta(raw_window(a['fpga'],7)[-1],raw_window(b['fpga'],7)[-1])
  assert diag==s['kd07_diagnostics']==load(c/'kd07-diagnostics-delta.json')
  delta=fpga_counters(a['fpga'],b['fpga']);streams={}
  for src,dst in PAIRS:
   e=s['receivers'][dst]
   compatible=dict(status='PASS_SEQUENCES_NOT_THROUGHPUT',sequence_validation_pass=True,run=dict(rc=e['rc'],timeout=False,interrupted=False,finish_called=e['finished'],output=e['output']),stable_snapshots=dict(ack_sent=e['acked'],before=dict(fpga=a['fpga'],nic=a['nic'][dst]),after=dict(fpga=b['fpga'],nic=b['nic'][dst])))
   checked=review_sustained(compatible,BANKS[src]) if count==800000 else review(compatible,count,BANKS[src])
   assert checked==s['reviews'][dst] and empty(s['cleanup'][dst])
   streams[dst]=checked
  policy=compare_static(*[load(c/n) for n in ('policy-before-inventory.json','policy-after-inventory.json','policy-before-nm.json','policy-after-nm.json','policy-before-profile-hashes.json','policy-after-profile-hashes.json')])
  assert policy==load(c/'static-policy-review.json') and policy['status']=='PASS_OBSERVED_STATIC_POLICY'
  w=load(c/'generator-watch.json');assert w['rc']==0 and not w['timeout'] and not w['interrupted'] and not w['group_stop_reason']
  for side in ('baseline_snapshot','final_snapshot'):assert s[side]['status']=='CAPTURED_GROUP_ATTACHED_NOT_CONSERVATION_SIGNOFF'
  ends=[]
  for text in s['generator']['generator_results'].values():
   match=re.search(r'started:\s*(\d+)us\s+stopped:\s*(\d+)us',text);assert match;ends.append(tuple(map(int,match.groups())))
  if count==800000:
   assert w['command_budget']['remaining_ns']>=13000000000 and w['command_budget']['command_timeout_s']==12
   assert a['finished_monotonic_ns']<min(e['deadline_ns'] for e in s['receivers'].values())-13000000000
  assert b['finished_monotonic_ns']<min(e['finished_observed_ns'] for e in s['receivers'].values())+9000000000
  reports[name]=dict(count_per_stream=count,total_unique=count*3,streams=streams,diagnostics=diag,fpga_delta=delta,host_generator_overlap_us=min(v[1] for v in ends)-max(v[0] for v in ends),host_generator_duration_us=[v[1]-v[0] for v in ends])
 assert root['status']=='PASS_FRESH_PROOFS_SANITY_MIN_AND_MID'
 assert load(P/'lease-release.json')==dict(local_reacquire=True,remote_session_closed=True)
 result=dict(status='PASS_REPLAYED_KD07_CYCLE_SANITY_MIN_AND_MID',trials=reports,scope='Two finite3x80000 concurrent60/512byte trials plus sanity. Host timing not calibrated packet wire pacing; no full11/CPU or historical loss fix proof.')
 (P/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':audit()
