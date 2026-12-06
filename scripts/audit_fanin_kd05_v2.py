#!/usr/bin/env python3
"""Replay failed control: preserve loss and invalid host-counter epoch separately."""
import json,hashlib
from pathlib import Path
from afxdp_fanin_live import raw_window
from afxdp_fanin_contract import plan,validated_rx_delta,snapshot_check,conservation
from kd05_fanin_provider import snapshot
from afxdp_two_source_transcript import Transcript
from afxdp_trial_checks import nic_stats
r=Path(__file__).resolve().parents[1];p=r/'evidence/fanin-kd05-hardware-v2-2026-10-24';d=p/'deploy';o=p/'results';c=o/'fanin-control-100'
for line in (d/'hashes.txt').read_text().splitlines():
 h,n=line.split();assert hashlib.sha256((d/n).read_bytes()).hexdigest()==h
summary=json.loads((o/'summary.json').read_text());assert summary['status']=='FAIL' and summary['error']=="ValueError('NIC counter decreased/reset')"
S=[('enp23s0','00:c0:88:01:f6:42'),('enp25s0','00:c0:88:01:f6:44')]
t=Transcript(S,5);lines=(c/'receiver-stdout.txt').read_text().splitlines()
for line in lines[:4]:t.feed(line)
t.ack(t.owned)
for line in lines[4:]:t.feed(line)
streams=t.finish(0)
a=snapshot(raw_window(json.loads((c/'baseline-attempt-2-kd05.json').read_text()))[-1]);b=snapshot(raw_window(json.loads((c/'final-attempt-0-kd05.json').read_text()))[-1])
rx=validated_rx_delta(a,b);tx=snapshot_check(a,b);missing=sum(v['missing'] for v in streams.values())
assert missing==2 and tx==[2,0,0] and sum(x['unique'] for x in streams.values())==198
try:conservation(plan('fanin-control-100','enp23s0','enp21s0'),streams,rx,tx,{'enp23s0':2,'enp25s0':1})
except ValueError:pass
else:raise AssertionError('Lossy control incorrectly passed')
measurements=[]
for f in sorted(c.glob('tool-*.json')):
 output=json.loads(f.read_text()).get('output','')
 if 'rx_missed_errors:' in output:measurements.append(nic_stats(output))
assert len(measurements)==2
reset={k:[measurements[0][k],v] for k,v in measurements[1].items() if v<measurements[0][k]}
assert reset and 'rx_queue_1_packets' in reset
assert not (o/'fanin-overload-100').exists()
assert summary['pktgen_absent'] and summary['pcs_ready'] and all(all(x[k]==0 for k in ('prog_id','drv_prog_id','skb_prog_id','hw_prog_id')) for x in summary['final_xdp'].values())
result=dict(status='REPLAYED_FAILED_CONTROL_LOSS_AND_INVALID_NIC_EPOCH',raw_status='FAIL',offered=200,unique=198,missing=missing,rx_delta=rx,tx_overflow_delta=tx,native_owned_id=t.owned,native_kernel_errors=0,nic_epoch_reset=reset,overload_attempted=False,scope='Native tagged sequence/header and FPGA loss corroboration; NIC before/after outside attachment invalid. Not a passing control, not wire-rate qualification.')
(p/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
