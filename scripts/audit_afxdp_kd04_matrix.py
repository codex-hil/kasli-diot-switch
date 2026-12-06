#!/usr/bin/env python3
"""Strict offline replay of existing bounded KD04 profiles; no device actions."""
import hashlib,json,re,sys
from pathlib import Path
from afxdp_trial_checks import nic_delta,fpga_counters
from run_afxdp_cycle import PAIRS,BANKS
from run_afxdp_duplex import verify_source_proof
from afxdp_group_executor import generator_group_check
from ekf_static_review import compare_static
from run_afxdp_probe import empty,sequence_result
from decode_panel_first_fault import StreamDecoder
from panel_counter_window import validate
from afxdp_load_profiles import profile_values
from afxdp_sustained_plan import PROFILE,sustained_values
PIN='8587f347ced96fee1416e42578a4980674c201b9f6df7331b1bb77e7aa8633b6'
CANDIDATE='36d8f31d4f0787f8966f2477c0ca3178d33dd40d6b4e94ff65d40ece6e39097d'
PLAN=(('cycle-repeat-a',PROFILE),('cycle-minimum','min-80k'),('cycle-middle','mid-80k'),('cycle-repeat-b',PROFILE))
def audit_trial(directory,profile,queues):
 directory=Path(directory)
 load=lambda name:json.loads((directory/name).read_text())
 values=sustained_values() if profile==PROFILE else profile_values(profile)
 count=values['count'];s=load('summary.json')
 assert s['status']=='PASS_GROUP_RX_TRIAL' and not s['cleanup_errors'] and s['probe_sha256']==PIN and s['rx_queue_map']==queues
 generator_group_check(s['generator'],PAIRS,values)
 a,b=s['baseline_snapshot'],s['final_snapshot']
 for capture in (a['fpga'],b['fpga']):
  decoder=StreamDecoder();decoded=decoder.feed(bytes.fromhex(capture['raw_hex']))
  assert decoded==capture['packets'] and not decoder.bad_packets and validate(decoded,4)
  assert capture['status']=='VALID_COUNTER_PACKETS' and not capture['sequence_gaps'] and capture['generations_advance']
  assert all(p['link_mask']==7 for p in decoded)
  assert all(bank['first_fault_raw']==0 and bank['first_fault'] is None for packet in decoded for bank in packet['banks'])
 deltas=fpga_counters(a['fpga'],b['fpga']);streams={}
 for src,dst in PAIRS:
  e=s['receivers'][dst];assert e['rc']==0 and e['finished'] and e['acked'] and e['error'] is None
  records=[json.loads(t) for t in e['output'].splitlines() if t.startswith('{')]
  assert sequence_result(records,count)
  seq=next(t for t in records if 'sequence_status' in t);probe=next(t for t in records if 'cleanup_ok' in t)
  assert seq['unique']==count and seq['missing']==0 and deltas[BANKS[src]]['checked_eof']>=count
  assert probe['zero_copy'] and probe['statistics_valid'] and probe['cleanup_ok']
  assert all(probe[k]==0 for k in ('malformed','rx_dropped','rx_invalid_descs','rx_ring_full'))
  assert probe['packets']==count+seq['foreign'] and empty(s['cleanup'][dst])
  nic_delta(a['nic'][dst],b['nic'][dst]);streams[dst]=dict(source=src,source_bank=BANKS[src],**seq)
 policy=compare_static(*[load(n) for n in ('policy-before-inventory.json','policy-after-inventory.json','policy-before-nm.json','policy-after-nm.json','policy-before-profile-hashes.json','policy-after-profile-hashes.json')])
 assert policy==load('static-policy-review.json') and policy['status']=='PASS_OBSERVED_STATIC_POLICY'
 w=load('generator-watch.json');assert w['rc']==0 and not w['timeout'] and not w['interrupted'] and not w['group_stop_reason']
 timeout,reserve=(12,13) if profile==PROFILE else (3,4)
 assert w['command_budget']['command_timeout_s']==timeout and w['command_budget']['remaining_ns']>=reserve*1_000_000_000
 assert a['finished_monotonic_ns']<min(e['deadline_ns'] for e in s['receivers'].values())-reserve*1_000_000_000
 assert b['finished_monotonic_ns']<min(e['finished_observed_ns'] for e in s['receivers'].values())+9_000_000_000
 ends=[]
 for text in s['generator']['generator_results'].values():
  m=re.search(r'started:\s*(\d+)us\s+stopped:\s*(\d+)us',text);assert m;ends.append(tuple(map(int,m.groups())))
 return dict(profile=profile,values=values,unique=3*count,missing=0,streams=streams,fpga_delta=deltas,unattributed_ingress=sum(d['checked_eof'] for d in deltas)-3*count,host_overlap_us=min(x[1] for x in ends)-max(x[0] for x in ends))
def main(base):
 base=Path(base);p=base/'results';root=json.loads((p/'summary.json').read_text())
 for line in (p/'hashes.txt').read_text().splitlines():
  pin,name=line.split();assert hashlib.sha256((base/'deploy'/name).read_bytes()).hexdigest()==pin,name
 assert root['status']=='PASS_FRESH_PROOFS_AND_MATRIX' and root['candidate_sha256']==CANDIDATE and root['probe_sha256']==PIN and root['ingress_kbytes']==4 and not root['programmed']
 assert root['final_pcs_ready'] and root['pktgen_absent_after'] and set(root['final_xdp'])==set(BANKS) and all(empty(v) for v in root['final_xdp'].values())
 queues=root['queues'];assert set(queues)==set(BANKS) and all(type(q) is int and q in (1,2) for q in queues.values())
 assert all(step['rc']==0 for step in root['steps'])
 assert [(s['name'],s['profile']) for s in root['steps'] if 'profile' in s]==list(PLAN)
 proofs=[verify_source_proof(p/name,PIN,src,dst,bank) for name,src,dst,bank in [('forward','enp23s0','enp21s0',2),('reverse','enp21s0','enp23s0',0),('third','enp25s0','enp23s0',1)]]
 cases={label:audit_trial(p/label,profile,queues) for label,profile in PLAN}
 report=dict(status='PASS_REPLAYED_KD04_4K_MATRIX',candidate_sha256=CANDIDATE,native_sha256=PIN,proofs=proofs,cases=cases,total_unique=sum(c['unique'] for c in cases.values()),total_missing=0,cleanup='PASS',leases_released=True,scope='Two closed10s maximum-frame trials plus two finite1s minimum/middle trials, not calibrated wire-rate, all-load/full11/CPU or asymmetric-congestion qualification.')
 (base/'audit.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'evidence/afxdp-kd04-ib4-matrix-v1-2026-10-24')
