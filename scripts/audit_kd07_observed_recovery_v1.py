#!/usr/bin/env python3
"""Offline replay of bounded KD07 trial; never upgrades failed control to PASS."""
import hashlib,json
from pathlib import Path
from afxdp_fanin_live import raw_window
from kd07_fanin_provider import snapshot,diagnostics_delta
from afxdp_fanin_contract import plan,validated_rx_delta,snapshot_check,conservation
from afxdp_trial_checks import nic_delta
from afxdp_two_source_transcript import Transcript
p=Path(__file__).resolve().parents[1]/'evidence/kd07-observed-recovery-v1-2026-10-24';d=p/'deploy';o=p/'results'
for line in (d/'hashes.txt').read_text().splitlines():
 h,n=line.split();assert hashlib.sha256((d/n).read_bytes()).hexdigest()==h,n
s=json.loads((o/'summary.json').read_text())
assert s['pktgen_absent'] and s['pcs_ready']
assert all(all(v[k]==0 for k in ('prog_id','drv_prog_id','skb_prog_id','hw_prog_id')) for v in s['final_xdp'].values())
rows=[]
labels=(('control-before','fanin-control-20k-100'),('overload','fanin-overload-100'),('control-after','fanin-control-20k-100'))
for repetition,(label,profile) in enumerate(labels,1):
 c=o/label
 if not c.exists():continue
 before=sorted(c.glob('baseline-attempt-*-kd7.json'));after=c/'final-attempt-0-kd7.json'
 if not before or not after.exists():rows.append(dict(profile=profile,status='INCOMPLETE_NO_FINAL_SNAPSHOT'));continue
 a_raw=raw_window(json.loads(before[-1].read_text()),7)[-1];b_raw=raw_window(json.loads(after.read_text()),7)[-1]
 a,b=snapshot(a_raw),snapshot(b_raw);diag=diagnostics_delta(a_raw,b_raw)
 assert diag==json.loads((c/'kd07-diagnostics-delta.json').read_text())
 from afxdp_background_interval import observer_interval
 observer=json.loads((c/'background.json').read_text());stored=json.loads((c/'background-interval-review.json').read_text())
 assert observer_interval(observer,stored['measurement_start_ns'],stored['measurement_end_ns'])==stored
 stable=all(row['counter_deltas'][k]==0 for row in diag['tx_progress'] for k in ('link_down_edges','reset_rise_edges','inactive_cycles'))
 t=Transcript([('enp23s0','00:c0:88:01:f6:42'),('enp25s0','00:c0:88:01:f6:44')],5)
 lines=(c/'receiver-stdout.txt').read_text().splitlines()
 for line in lines[:4]:t.feed(line)
 t.ack(t.owned)
 for line in lines[4:]:t.feed(line)
 streams=t.finish(0)
 bn=json.loads((c/'baseline-nic-attached.json').read_text());an=json.loads((c/'final-nic-attached.json').read_text())
 assert bn['owned']==an['owned']==t.owned and bn['monotonic_ns']<t.deadline<=an['monotonic_ns']
 assert nic_delta(bn['stats'],an['stats'])==json.loads((c/'nic-delta.json').read_text())
 rx,tx=validated_rx_delta(a,b),snapshot_check(a,b)
 unique=sum(row['unique'] for row in streams.values())
 assert diag['tx_progress'][0]['counter_deltas']['accepted_byte_cycles']>=unique*1526 # Includes unattributed background; not exact-byte attribution
 try:grade=conservation(plan(profile,'enp23s0','enp21s0'),streams,rx,tx,{'enp23s0':2,'enp25s0':1})
 except ValueError as e:grade=dict(status='FAIL_CONTROL_OR_ACCOUNTING',reason=str(e))
 rows.append(dict(repetition=repetition,stable_tx=stable,profile=profile,grade=grade,streams=streams,rx_delta=rx,tx_delta=tx,diagnostics=diag,nic_attached_epoch_valid=True))
 if not grade['status'].startswith('PASS_') or not stable:assert all(not (o/n).exists() for n,_ in labels[repetition:])
passed=s['status']=='PASS_FINITE_KD07_CONGESTION_RECOVERY' and len(rows)==3 and all(row.get('grade',{}).get('status','').startswith('PASS_') and row.get('stable_tx') for row in rows)
result=dict(status='PASS_REPLAYED_CONGESTION_RECOVERY' if passed else 'REPLAYED_OBSERVATION_NOT_AUTOMATIC_PASS',raw_trial_status=s['status'],error=s.get('error'),profiles=rows,cleanup='XDP empty, pktgen absent, PCS ready',scope='Finite observations; requested pktgen rate is not calibrated wire pacing or proof of cause')
release=json.loads((p/'lease-release.json').read_text());assert release['local_reacquire'] and release['remote_session_closed']
(p/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
