#!/usr/bin/env python3
"""Replay the finite80000-frame observation, never infer wire pacing."""
import json,hashlib
from pathlib import Path
from afxdp_background_review import review,generator_check
from afxdp_fanin_live import raw_window
from kd07_fanin_provider import diagnostics_delta
p=Path(__file__).resolve().parents[1]/'evidence/kd07-max80k-source25-v1-2026-10-24';d=p/'deploy';o=p/'results';c=o/'max-80k'
for line in (d/'hashes.txt').read_text().splitlines():
 h,n=line.split();assert hashlib.sha256((d/n).read_bytes()).hexdigest()==h,n
s=json.loads((o/'summary.json').read_text());trial=json.loads((c/'summary.json').read_text())
assert s['pktgen_absent'] and s['pcs_ready'] and all(all(v[k]==0 for k in ('prog_id','drv_prog_id','skb_prog_id','hw_prog_id')) for v in s['final_xdp'].values())
r=json.loads((c/'receiver.json').read_text());g=json.loads((c/'generator.json').read_text())
generator_check(g,'enp25s0','enp21s0',80000,1514,80000)
report=review(r,80000,1);stable=r['stable_snapshots'];diag=diagnostics_delta(raw_window(stable['before']['fpga'],7)[-1],raw_window(stable['after']['fpga'],7)[-1])
assert all(v==0 for v in diag['tx_overflow']) and all(row['counter_deltas'][k]==0 for row in diag['tx_progress'] for k in ('link_down_edges','reset_rise_edges','inactive_cycles'))
assert diag==json.loads((c/'kd07-diagnostics-delta.json').read_text())
assert diag['tx_progress'][0]['counter_deltas']['accepted_byte_cycles']==80000*1526
assert trial['static_policy_review']['status']=='PASS_OBSERVED_STATIC_POLICY' and all(trial[k] is True for k in ('independent_xdp_empty','independent_pcs_ready','pktgen_absent_after'))
assert s['status']=='PASS_FINITE_KD07_MAX80K' and trial['status']=='PASS_BACKGROUND_RX_TRIAL'
lease=json.loads((p/'lease-release.json').read_text());assert lease['local_reacquire'] and lease['remote_session_closed']
result=dict(status='PASS_REPLAYED_FINITE_KD07_MAX80K',requested_count=80000,requested_pps=80000,nominal_wire_bits_per_s=80000*(1514+24)*8,background_review=report,diagnostics=diag,scope='One finite nominal1s single-stream observation. Actual per-packet pacing and sustained throughput not measured. Raw sequence/native/NIC/UART/static/cleanup evidence replayed.')
(p/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
