#!/usr/bin/env python3
"""Replay current finite-cycle evidence; prior FAIL records remain untouched."""
import hashlib,json,re,sys
from pathlib import Path
from run_afxdp_cycle import PAIRS,BANKS,verify_third_proof
from run_afxdp_duplex import verify_reverse_proof
from afxdp_group_executor import generator_group_check
from afxdp_background_review import review
from ekf_static_review import compare_static
from run_afxdp_probe import empty
root=Path(__file__).resolve().parents[1];base=root/'evidence/afxdp-wrap-sanity-v1-2026-10-23';p=base/'results';deploy=base/'deploy';pin='600a36aaec1e2c18cea60a08c7355e94feac412986af193d857455774ed93267'
for line in (p/'hashes.txt').read_text().splitlines():
 digest,name=line.split();assert hashlib.sha256((deploy/name).read_bytes()).hexdigest()==digest,name
proofs=[verify_reverse_proof(p/'reverse',pin),verify_third_proof(p/'third',pin)]
reports={}
for label,count,size,pps in [('cycle-sanity',1000,60,1000),('max-10k',10000,1514,10000),('max-80k',80000,1514,80000)]:
 c=p/label;load=lambda name:json.loads((c/name).read_text());s=load('summary.json')
 assert s['status']=='PASS_GROUP_RX_TRIAL' and s['cleanup_errors']==[]
 assert s['rx_queue_map']=={'enp21s0':1,'enp23s0':1,'enp25s0':1}
 generator_group_check(s['generator'],PAIRS,dict(count=count,size=size,pps=pps));a,b=s['baseline_snapshot'],s['final_snapshot']
 for src,dst in PAIRS:
  e=s['receivers'][dst];assert e['rc']==0 and e['acked'] and e['finished'] and e['error'] is None
  compatible=dict(status='PASS_SEQUENCES_NOT_THROUGHPUT',sequence_validation_pass=True,run=dict(rc=e['rc'],timeout=False,interrupted=False,finish_called=e['finished'],output=e['output']),stable_snapshots=dict(ack_sent=e['acked'],before=dict(fpga=a['fpga'],nic=a['nic'][dst]),after=dict(fpga=b['fpga'],nic=b['nic'][dst])))
  assert review(compatible,count,BANKS[src])==s['reviews'][dst]
  assert empty(s['cleanup'][dst])
 assert a['finished_monotonic_ns']<min(e['deadline_ns'] for e in s['receivers'].values())-4000000000
 assert b['finished_monotonic_ns']<min(e['finished_observed_ns'] for e in s['receivers'].values())+9000000000
 policy=compare_static(*[load(n) for n in ['policy-before-inventory.json','policy-after-inventory.json','policy-before-nm.json','policy-after-nm.json','policy-before-profile-hashes.json','policy-after-profile-hashes.json']]);assert policy==load('static-policy-review.json') and policy['status']=='PASS_OBSERVED_STATIC_POLICY'
 watch=load('generator-watch.json');assert watch['rc']==0 and not watch['timeout'] and not watch['interrupted'] and not watch['group_stop_reason']
 assert watch['command_budget']['command_timeout_s']==3 and watch['command_budget']['remaining_ns']>=4000000000
 ends=[]
 for text in s['generator']['generator_results'].values():
  match=re.search(r'started:\s*(\d+)us\s+stopped:\s*(\d+)us',text);assert match;ends.append(tuple(map(int,match.groups())))
 overlap=min(t[1] for t in ends)-max(t[0] for t in ends);assert overlap>0
 delta=next(iter(s['reviews'].values()))['fpga_delta']
 reports[label]=dict(status='PASS_REPLAYED_FINITE_CYCLE',unique_per_stream=count,total_unique=3*count,size_without_fcs=size,requested_pps_per_stream=pps,host_generator_overlap_us=overlap,host_generator_duration_us=[t[1]-t[0] for t in ends],fpga_delta=delta,receiver_foreign={n:r['receiver_foreign'] for n,r in s['reviews'].items()},static_policy='PASS',cleanup='PASS')
audit=dict(status='PASS_CURRENT_FINITE_RX_EVIDENCE',candidate_sha256='468e887c74a4c1ee003b0aab38f38164a7b03ba9df931fe87b063791a789c6ce',native_sha256=pin,proofs=proofs,profiles=reports,scope='Finite exact test sequence/header RX, pooled-lifetime counters. No calibrated wire-rate/sustained10s/full11/SoC or payload-isolation claim. Background excess remains unattributed.',board_programmed=False,leases_released=True)
(base/'audit.json').write_text(json.dumps(audit,indent=2)+'\n');print(json.dumps(reports,indent=2))
