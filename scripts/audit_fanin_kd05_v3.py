#!/usr/bin/env python3
"""Replay failed control: preserve loss and invalid host-counter epoch separately."""
import json,hashlib
from pathlib import Path
from afxdp_fanin_live import raw_window
from afxdp_fanin_contract import plan,validated_rx_delta,snapshot_check,conservation
from kd05_fanin_provider import snapshot
from afxdp_two_source_transcript import Transcript
from afxdp_trial_checks import nic_stats
r=Path(__file__).resolve().parents[1];p=r/'evidence/fanin-kd05-hardware-v3-2026-10-24';d=p/'deploy';o=p/'results';c=o/'fanin-control-20k-100'
for line in (d/'hashes.txt').read_text().splitlines():
 h,n=line.split();assert hashlib.sha256((d/n).read_bytes()).hexdigest()==h
summary=json.loads((o/'summary.json').read_text());assert summary['status']=='FAIL' and summary['error']=="ValueError('Static state/XDP changed')"
S=[('enp23s0','00:c0:88:01:f6:42'),('enp25s0','00:c0:88:01:f6:44')]
t=Transcript(S,5);lines=(c/'receiver-stdout.txt').read_text().splitlines()
for line in lines[:4]:t.feed(line)
t.ack(t.owned)
for line in lines[4:]:t.feed(line)
streams=t.finish(0)
a=snapshot(raw_window(json.loads((c/'baseline-attempt-2-kd05.json').read_text()))[-1]);b=snapshot(raw_window(json.loads((c/'final-attempt-0-kd05.json').read_text()))[-1])
rx=validated_rx_delta(a,b);tx=snapshot_check(a,b);missing=sum(v['missing'] for v in streams.values())
assert missing==1 and tx==[1,0,0] and sum(x['unique'] for x in streams.values())==199
try:conservation(plan('fanin-control-20k-100','enp23s0','enp21s0'),streams,rx,tx,{'enp23s0':2,'enp25s0':1})
except ValueError:pass
else:raise AssertionError('Lossy control incorrectly passed')
from afxdp_trial_checks import nic_delta
bn=json.loads((c/'baseline-nic-attached.json').read_text());an=json.loads((c/'final-nic-attached.json').read_text())
assert bn['owned']==an['owned']==t.owned and bn['monotonic_ns']<t.deadline<=an['monotonic_ns']
nd=nic_delta(bn['stats'],an['stats']);assert nd==json.loads((c/'nic-delta.json').read_text())
policy=json.loads((c/'static-review-2.json').read_text())
assert policy['status']=='FAIL_STATIC_POLICY' and set(policy['errors'])=={'enp21s0: sysfs carrier','enp21s0: sysfs operstate'}
recovered=json.loads((o/'post-recovered-review.json').read_text());assert recovered['status']=='PASS_OBSERVED_STATIC_POLICY' and recovered['pktgen_absent']
assert not (o/'fanin-overload-100').exists()
assert summary['pktgen_absent'] and summary['pcs_ready'] and all(all(x[k]==0 for k in ('prog_id','drv_prog_id','skb_prog_id','hw_prog_id')) for x in summary['final_xdp'].values())
result=dict(status='REPLAYED_FAILED_CONTROL_ONE_LOSS_EXACT_POLICY_RECOVERED',raw_status='FAIL',offered=200,unique=199,missing=missing,rx_delta=rx,tx_overflow_delta=tx,native_owned_id=t.owned,native_kernel_errors=0,nic_attached_delta=nd,post_recovery_policy=recovered['status'],overload_attempted=False,scope='Native missing1 matches TXdrop1; attached NIC samples valid/errorfree; immediate postdetach policy failed carrier/operstate, later independent exact policy recovered. Not passing control or wire-rate signoff.')
(p/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
