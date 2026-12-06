#!/usr/bin/env python3
"""Replay the observed sustained failure without weakening admission checks."""
import hashlib,json,re
from pathlib import Path
from afxdp_trial_checks import nic_delta,fpga_counters
from run_afxdp_cycle import PAIRS,BANKS,verify_third_proof
from run_afxdp_duplex import verify_reverse_proof
from afxdp_group_executor import generator_group_check
from ekf_static_review import compare_static
from run_afxdp_probe import empty
base=Path(__file__).resolve().parents[1]/'evidence/afxdp-kd04-sustained-v1-2026-10-24'
p=base/'results';c=p/'cycle-max-80k-10s'
load=lambda n:json.loads((c/n).read_text())
for line in (p/'hashes.txt').read_text().splitlines():
 digest,name=line.split();assert hashlib.sha256((base/'deploy'/name).read_bytes()).hexdigest()==digest,name
pin='8587f347ced96fee1416e42578a4980674c201b9f6df7331b1bb77e7aa8633b6'
proofbase=p
proofsummary=json.loads((proofbase/'summary.json').read_text());assert proofsummary['candidate_sha256']=='8ef6027b75c072fe06430d694952330c086ae98faadd39d690643054000d10e6'
from run_afxdp_duplex import verify_source_proof
proofs=[verify_source_proof(proofbase/'forward',pin,'enp23s0','enp21s0',2),verify_reverse_proof(proofbase/'reverse',pin),verify_third_proof(proofbase/'third',pin)]
s=load('summary.json');assert s['status']=='FAIL_GROUP' and s['cleanup_errors']==[] and s['probe_sha256']==pin
assert s['rx_queue_map']==dict.fromkeys(BANKS,1)
generator_group_check(s['generator'],PAIRS,dict(count=800000,size=1514,pps=80000))
a,b=s['baseline_snapshot'],s['final_snapshot']
from decode_panel_first_fault import StreamDecoder
from panel_counter_window import validate
for capture in (a['fpga'],b['fpga']):
 decoder=StreamDecoder();decoded=decoder.feed(bytes.fromhex(capture['raw_hex']))
 assert decoded==capture['packets'] and decoder.bad_packets==0 and validate(decoded,4)
# A passing checker MUST reject this trial's hardware overflow.
try:fpga_counters(a['fpga'],b['fpga'])
except ValueError as e:assert str(e)=='FPGA reset/error/drop'
else:raise AssertionError('Overflow was accepted')
deltas=[];faults=[]
for capture in (a['fpga'],b['fpga']):
 assert capture['status']=='VALID_COUNTER_PACKETS' and capture['sequence_gaps']==0 and capture['generations_advance']
 assert all(t['valid'] and t['error']==0 and t['link_mask']==7 for t in capture['packets'])
for x,y in zip(a['fpga']['packets'][-1]['banks'],b['fpga']['packets'][-1]['banks']):
 d={k:y['counters'][k]-v for k,v in x['counters'].items()};assert all(v>=0 for v in d.values())
 assert all(d[k]==0 for k in ('phy_error_cause','crc_error_cause','final_revert','reject_metadata_only','reject_both'))
 assert d['fifo_overflow']==d['reject_data_only']>0;deltas.append(d)
 assert x['first_fault_raw']==0 and x['first_fault'] is None
 fault=y['first_fault'];assert fault['free_words']==45 and fault['pending_words']==46 and fault['allocating_words']==0
 assert fault['headroom_failed'] and fault['metadata_ready'] and not any(fault[k] for k in ('size_failed','earlier_sticky','precommit','saturated','first_at_commit'))
 faults.append(dict(port=y['port'],raw=y['first_fault_raw'],decoded=fault))
streams={}
for src,dst in PAIRS:
 e=s['receivers'][dst];assert e['rc']==1 and e['finished'] and e['acked'] and e['error'] is None
 records=[json.loads(t) for t in e['output'].splitlines() if t.startswith('{')]
 seq=next(t for t in records if 'sequence_status' in t);probe=next(t for t in records if 'cleanup_ok' in t)
 assert seq['sequence_status']=='FAIL' and seq['unique']+seq['missing']==800000
 assert all(seq[k]==0 for k in ('duplicates','reordered','invalid_sequence','wrong_source','malformed_frames'))
 assert probe['cleanup_ok'] and probe['zero_copy'] and probe['statistics_valid']
 assert all(probe[k]==0 for k in ('malformed','rx_dropped','rx_invalid_descs','rx_ring_full'))
 assert probe['packets']==seq['unique']+seq['foreign'] and seq['missing']==deltas[BANKS[src]]['fifo_overflow']
 assert empty(s['cleanup'][dst]);nic_delta(a['nic'][dst],b['nic'][dst])
 streams[dst]=dict(source=src,source_bank=BANKS[src],**seq)
policy=compare_static(*[load(n) for n in ['policy-before-inventory.json','policy-after-inventory.json','policy-before-nm.json','policy-after-nm.json','policy-before-profile-hashes.json','policy-after-profile-hashes.json']]);assert policy==load('static-policy-review.json') and policy['status']=='PASS_OBSERVED_STATIC_POLICY'
w=load('generator-watch.json');assert w['rc']==0 and not w['timeout'] and not w['interrupted'] and not w['group_stop_reason']
assert w['command_budget']['command_timeout_s']==12 and w['command_budget']['remaining_ns']>=13_000_000_000
assert a['finished_monotonic_ns']<min(e['deadline_ns'] for e in s['receivers'].values())-13_000_000_000
assert b['finished_monotonic_ns']<min(e['finished_observed_ns'] for e in s['receivers'].values())+9_000_000_000
ends=[]
for text in s['generator']['generator_results'].values():
 m=re.search(r'started:\s*(\d+)us\s+stopped:\s*(\d+)us',text);assert m;ends.append(tuple(map(int,m.groups())))
root=json.loads((p/'summary.json').read_text());assert all(empty(v) for v in root['final_xdp'].values())
assert root['final_pcs_ready'] and root['pktgen_absent_after']
report=dict(first_faults=faults,status='REPLAY_CONFIRMED_KD04_FIRST_HEADROOM_REJECTIONS',native_sha256=pin,proofs=proofs,streams=streams,fpga_delta=deltas,total_missing=sum(v['missing'] for v in streams.values()),host_generator_overlap_us=min(v[1] for v in ends)-max(v[0] for v in ends),host_generator_duration_us=[v[1]-v[0] for v in ends],cleanup='PASS',static_policy='PASS',leases_released=True,scope='Bounded10s profile; missing test sequences match per-source overflow and data-only safety rejection. Metadata/both causes zero. First captured rejection in each bank is headroom45 vs pending46 words; size/sticky guards false, metadata ready. Root cause of delayed/free-space accounting vs offered traffic remains to be investigated. Extra ingress EOF remains unattributed; no calibrated wire-rate measurement.')
(base/'audit.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
