#!/usr/bin/env python3
"""Offline replay of bounded KD06 trial; never upgrades failed control to PASS."""
import hashlib,json
from pathlib import Path
from afxdp_fanin_live import raw_window
from kd06_fanin_provider import snapshot,diagnostics_delta
from afxdp_fanin_contract import plan,validated_rx_delta,snapshot_check,conservation
from afxdp_trial_checks import nic_delta
from afxdp_two_source_transcript import Transcript
p=Path(__file__).resolve().parents[1]/'evidence/fanin-kd06-hardware-v1-2026-10-24';d=p/'deploy';o=p/'results'
for line in (d/'hashes.txt').read_text().splitlines():
 h,n=line.split();assert hashlib.sha256((d/n).read_bytes()).hexdigest()==h,n
s=json.loads((o/'summary.json').read_text())
assert s['pktgen_absent'] and s['pcs_ready']
assert all(all(v[k]==0 for k in ('prog_id','drv_prog_id','skb_prog_id','hw_prog_id')) for v in s['final_xdp'].values())
rows=[]
for profile in ('fanin-control-20k-100','fanin-overload-100'):
 c=o/profile
 if not c.exists():continue
 before=sorted(c.glob('baseline-attempt-*-kd6.json'));after=c/'final-attempt-0-kd6.json'
 if not before or not after.exists():rows.append(dict(profile=profile,status='INCOMPLETE_NO_FINAL_SNAPSHOT'));continue
 a_raw=raw_window(json.loads(before[-1].read_text()),6)[-1];b_raw=raw_window(json.loads(after.read_text()),6)[-1]
 a,b=snapshot(a_raw),snapshot(b_raw);diag=diagnostics_delta(a_raw,b_raw)
 assert diag==json.loads((c/'kd06-diagnostics-delta.json').read_text())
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
 try:grade=conservation(plan(profile,'enp23s0','enp21s0'),streams,rx,tx,{'enp23s0':2,'enp25s0':1})
 except ValueError as e:grade=dict(status='FAIL_CONTROL_OR_ACCOUNTING',reason=str(e))
 rows.append(dict(profile=profile,grade=grade,streams=streams,rx_delta=rx,tx_delta=tx,diagnostics=diag,nic_attached_epoch_valid=True))
 if profile=='fanin-control-20k-100' and not grade['status'].startswith('PASS_'):assert not (o/'fanin-overload-100').exists()
result=dict(status='REPLAYED_OBSERVATION_NOT_AUTOMATIC_PASS',raw_trial_status=s['status'],error=s.get('error'),profiles=rows,cleanup='XDP empty, pktgen absent, PCS ready',scope='Finite observations; requested pktgen rate is not calibrated wire pacing or proof of cause')
(p/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
