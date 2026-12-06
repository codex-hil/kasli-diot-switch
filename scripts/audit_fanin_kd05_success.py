#!/usr/bin/env python3
"""Replay actual successful fan-in records; never infer PASS from root exit alone."""
import hashlib,json,sys
from pathlib import Path
from unittest.mock import patch
from afxdp_fanin_live import raw_window,source_proof
from afxdp_fanin_contract import plan,validated_rx_delta,snapshot_check,conservation
from kd05_fanin_provider import snapshot
from afxdp_two_source_transcript import Transcript
from afxdp_trial_checks import nic_delta
p=Path(sys.argv[1]);o=p/'results';d=p/'deploy'
for line in (d/'hashes.txt').read_text().splitlines():
 h,n=line.split();assert hashlib.sha256((d/n).read_bytes()).hexdigest()==h
root=json.loads((o/'summary.json').read_text());assert root['status']=='PASS_FINITE_FANIN_CONTROL_AND_OVERLOAD' and root['programmed'] is False
sources=['enp23s0','enp25s0'];banks={'enp23s0':2,'enp25s0':1};proofs={}
for s in sources:
 proof=o/('proof-'+s)
 with patch('afxdp_fanin_live.time.time',return_value=(proof/'summary.json').stat().st_mtime+1),patch('afxdp_fanin_live.socket.if_nametoindex',return_value=5):proofs[s]=source_proof(proof,s,'enp21s0')
assert set(proofs.values())=={1}
control=sys.argv[2] if len(sys.argv)>2 else 'fanin-control-100'
assert control in ('fanin-control-100','fanin-control-20k-100')
trials=[]
for profile in (control,'fanin-overload-100'):
 r=o/profile;cmd=json.loads((r/'receiver-command.json').read_text());assert cmd[1:8]==['--execute-two','enp21s0','1','20000','100','100','1514']
 transcript=Transcript(list(zip(sources,cmd[8:])),5);lines=(r/'receiver-stdout.txt').read_text().splitlines()
 for line in lines[:4]:transcript.feed(line)
 transcript.ack(transcript.owned)
 for line in lines[4:]:transcript.feed(line)
 streams=transcript.finish(0)
 captures={phase:sorted(r.glob(phase+'-attempt-*-kd05.json')) for phase in ('baseline','final')}
 assert captures['baseline'] and len(captures['final'])==1
 before=snapshot(raw_window(json.loads(captures['baseline'][-1].read_text()))[-1])
 after=snapshot(raw_window(json.loads(captures['final'][0].read_text()))[-1])
 rx=validated_rx_delta(before,after);tx=snapshot_check(before,after)
 result=conservation(plan(profile,sources[0],'enp21s0'),streams,rx,tx,banks)
 assert result==json.loads((r/'summary.json').read_text())
 policy=list(r.glob('static-review-*.json'));assert len(policy)==2 and all(json.loads(f.read_text())['status']=='PASS_OBSERVED_STATIC_POLICY' for f in policy)
 nd=json.loads((r/'nic-delta.json').read_text())
 if (r/'baseline-nic-attached.json').exists():
  bn=json.loads((r/'baseline-nic-attached.json').read_text());an=json.loads((r/'final-nic-attached.json').read_text())
  assert bn['owned']==an['owned']==transcript.owned
  assert bn['monotonic_ns']<transcript.deadline<=an['monotonic_ns']
  assert nic_delta(bn['stats'],an['stats'])==nd
 assert all(v==0 for k,v in nd.items() if any(w in k for w in ('error','drop','missed','timeout','fifo')))
 trials.append(dict(profile=profile,rx_delta=rx,tx_delta=tx,native_owned_id=transcript.owned,result=result,baseline_windows=len(captures['baseline'])))
assert root['pcs_ready'] and root['pktgen_absent'] and all(all(v[k]==0 for k in ('prog_id','drv_prog_id','skb_prog_id','hw_prog_id')) for v in root['final_xdp'].values())
report=dict(status='PASS_REPLAYED_FINITE_FANIN_CONTROL_AND_OVERLOAD',source_queues=proofs,trials=trials,scope='Finite2x100 tagged native sequence/header observations plus lifetime CSR and background bounds; not sustained or independently calibrated wire-rate. No raw full Ethernet capture; ordering follows qualified hashed controller path.')
(p/'audit.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
