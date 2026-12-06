#!/usr/bin/env python3
"""Replay finite physical congestion and frozen queue history; no hardware I/O."""
import hashlib,json
from pathlib import Path
from afxdp_fanin_live import raw_window
from kd08_fanin_provider import snapshot,diagnostics_delta
from afxdp_fanin_contract import plan,validated_rx_delta,snapshot_check,conservation
from afxdp_trial_checks import nic_delta
from afxdp_two_source_transcript import Transcript
from afxdp_background_review import review
from assemble_panel_trace import from_capture
p=Path(__file__).resolve().parents[1]/'evidence/kd08-first-reject-v1-2026-10-25';o=p/'results';c=o/'overload'
for line in (p/'deploy/hashes.txt').read_text().splitlines():
 h,n=line.split();assert hashlib.sha256((p/'deploy'/n).read_bytes()).hexdigest()==h,n
for n,h in json.loads((p/'result_hashes.json').read_text()).items():assert hashlib.sha256((o/n).read_bytes()).hexdigest()==h,n
s=json.loads((o/'summary.json').read_text());assert s['status']=='PASS_FINITE_KD08_FIRST_REJECT_CAPTURE' and not s['programmed']
assert s['pktgen_absent'] and s['pcs_ready'] and all(all(v[k]==0 for k in ('prog_id','drv_prog_id','skb_prog_id','hw_prog_id')) for v in s['final_xdp'].values())
for source,bank in [('enp23s0',2),('enp25s0',1)]:
 summary=json.loads((o/f'proof-{source}/summary.json').read_text());receiver=json.loads((o/f'proof-{source}/receiver.json').read_text())
 assert summary['status']=='PASS_BACKGROUND_RX_TRIAL'
 assert review(receiver,1000,bank)==summary['background_review']
a_raw=raw_window(json.loads(sorted(c.glob('baseline-attempt-*-kd8.json'))[-1].read_text()),8)[-1]
b_raw=raw_window(json.loads((c/'final-attempt-0-kd8.json').read_text()),8)[-1]
a,b=snapshot(a_raw),snapshot(b_raw);diag=diagnostics_delta(a_raw,b_raw)
assert diag==json.loads((c/'kd08-diagnostics-delta.json').read_text())
assert all(row['counter_deltas'][k]==0 for row in diag['tx_progress'] for k in ('link_down_edges','reset_rise_edges','inactive_cycles'))
t=Transcript([('enp23s0','00:c0:88:01:f6:42'),('enp25s0','00:c0:88:01:f6:44')],5)
lines=(c/'receiver-stdout.txt').read_text().splitlines()
for line in lines[:4]:t.feed(line)
t.ack(t.owned)
for line in lines[4:]:t.feed(line)
streams=t.finish(0);bn=json.loads((c/'baseline-nic-attached.json').read_text());an=json.loads((c/'final-nic-attached.json').read_text())
assert bn['owned']==an['owned']==t.owned and bn['monotonic_ns']<t.deadline<=an['monotonic_ns']
assert nic_delta(bn['stats'],an['stats'])==json.loads((c/'nic-delta.json').read_text())
rx,tx=validated_rx_delta(a,b),snapshot_check(a,b)
grade=conservation(plan('fanin-overload-100','enp23s0','enp21s0'),streams,rx,tx,{'enp23s0':2,'enp25s0':1})
assert grade==json.loads((c/'summary.json').read_text())
history=from_capture(json.loads((c/'history-attached-kd08.json').read_text()));assert history==json.loads((c/'history-assembled.json').read_text())
assert history['port']==0 and history['rows'][-1]['event']&4
fault=diag['ports'][0]['first_fault_decoded'];unsafe=[r for r in history['rows'] if r['event']&16]
assert len(unsafe)==1 and diag['ports'][0]['first_fault_before']==0
u=unsafe[0];assert (u['free'],u['pending'],u['allocating'])==(fault['free_words'],fault['pending_words'],fault['allocating_words'])
assert fault['headroom_failed'] and not fault['size_failed'] and fault['metadata_ready']
last=history['rows'][-1];assert last['ordinal']==u['ordinal'] and last['pending']+last['allocating']>last['free']
assert diag['ports'][0]['causes']=={'data_only':grade['tx_overflow'],'metadata_only':0,'both':0}
assert diag['tx_progress'][0]['counter_deltas']['accepted_byte_cycles']>=grade['unique']*1526
release=json.loads((p/'lease-release.json').read_text());assert release['local_reacquire'] and release['remote_session_closed'] and not (p/'remaining-processes.txt').read_text().strip()
report=dict(status='PASS_REPLAYED_FINITE_FIRST_REJECT_CAPTURE',grade=grade,streams=streams,rx_delta=rx,tx_delta=tx,first_unsafe=u,first_reject=last,first_fault=fault,history_rows=len(history['rows']),history_session=history['session'],history_wire_packets=history['wire_packets'],history_duplicate_rows=history['duplicate_rows'],cycles_unsafe_to_reject=last['cycle']-u['cycle'],scope='Finite deliberate congestion with bounded8background. First reject queue headroom observed; not original intermittent20k root cause, calibrated pacing or wire-rate proof. Link stability inside attached epoch only.',leases_released=True)
(p/'audit.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
