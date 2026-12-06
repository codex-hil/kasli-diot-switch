#!/usr/bin/env python3
"""Replay one instrumented control without turning loss into a passing verdict."""
import hashlib,json,sys
from pathlib import Path
from afxdp_fanin_live import raw_window
from kd09_fanin_provider import snapshot,diagnostics_delta
from afxdp_fanin_contract import plan,validated_rx_delta,snapshot_check,conservation
from afxdp_two_source_transcript import Transcript
from afxdp_trial_checks import nic_delta
from afxdp_background_review import review
from assemble_panel_rx_spacing_trace import from_capture
p=Path(__file__).resolve().parents[1]/(sys.argv[1] if len(sys.argv)>1 else 'evidence/kd09-recovery-hardware-v1-2026-10-26');o=p/'results';c=o/'overload'
deploy=Path(__file__).resolve().parents[1]/'evidence/kd09-recovery-qualification-v1-2026-10-26/frozen-recovery/deploy'
manifest=json.loads((p/'bundle.json').read_text())
for n,h in manifest['files'].items():assert hashlib.sha256((deploy/n).read_bytes()).hexdigest()==h,n
assert (o/'hashes.txt').read_bytes()==(deploy/'hashes.txt').read_bytes()
for n,h in json.loads((p/'result_hashes.json').read_text()).items():assert hashlib.sha256((o/n).read_bytes()).hexdigest()==h,n
s=json.loads((o/'summary.json').read_text());assert s['pktgen_absent'] and s['pcs_ready'] and not s['programmed']
assert all(all(x[k]==0 for k in ('prog_id','drv_prog_id','skb_prog_id','hw_prog_id')) for x in s['final_xdp'].values())
for src,bank in [('enp23s0',2),('enp25s0',1)]:
 source=json.loads((o/f'proof-{src}/summary.json').read_text());receiver=json.loads((o/f'proof-{src}/receiver.json').read_text())
 assert source['status']=='PASS_BACKGROUND_RX_TRIAL' and source['background_review']==review(receiver,1000,bank)
assert (c/'final-attempt-0-kd9.json').exists(),'Incomplete pressure: no attached final snapshot'
a_raw=raw_window(json.loads(sorted(c.glob('baseline-attempt-*-kd9.json'))[-1].read_text()),9)[-1];b_raw=raw_window(json.loads((c/'final-attempt-0-kd9.json').read_text()),9)[-1]
a,b=snapshot(a_raw),snapshot(b_raw);diag=diagnostics_delta(a_raw,b_raw);assert diag==json.loads((c/'kd09-diagnostics-delta.json').read_text())
assert all(row['counter_deltas'][k]==0 for row in diag['tx_progress'] for k in ('link_down_edges','reset_rise_edges','inactive_cycles'))
t=Transcript([('enp23s0','00:c0:88:01:f6:42'),('enp25s0','00:c0:88:01:f6:44')],5);lines=(c/'receiver-stdout.txt').read_text().splitlines()
for line in lines[:4]:t.feed(line)
t.ack(t.owned)
for line in lines[4:]:t.feed(line)
streams=t.finish(0);bn=json.loads((c/'baseline-nic-attached.json').read_text());an=json.loads((c/'final-nic-attached.json').read_text());assert bn['owned']==an['owned']==t.owned and bn['monotonic_ns']<t.deadline<=an['monotonic_ns']
assert nic_delta(bn['stats'],an['stats'])==json.loads((c/'nic-delta.json').read_text())
rx,tx=validated_rx_delta(a,b),snapshot_check(a,b)
try:grade=conservation(plan('fanin-overload-100','enp23s0','enp21s0'),streams,rx,tx,{'enp23s0':2,'enp25s0':1})
except ValueError as e:grade=dict(status='FAIL_PRESSURE_ACCOUNTING',reason=str(e))
observation=json.loads((c/'history-observation.json').read_text());history=None
if observation['status']=='COMPLETE_FROZEN_HISTORY_CAPTURED':
 history=from_capture(json.loads((c/'history-attached-kd09.json').read_text()));assert history==json.loads((c/'history-assembled.json').read_text())
else:assert observation['status']=='NO_FROZEN_HISTORY_DURING_CAPTURE'
rx_observation=json.loads((c/'rx-spacing-observation.json').read_text())
rx_history=raw_window(json.loads((c/'history-attached-kd09.json').read_text()),9)
rx_delta=diagnostics_delta(a_raw,rx_history[-1])
assert rx_observation['diagnostics']==rx_delta
assert rx_observation['status']==('CLEAN_LOCAL_RX_COUNTER_WINDOW' if rx_delta['rx_spacing_window_clean'] else 'RX_MEASUREMENT_NOT_QUALIFIED')
schedule=json.loads((c/'history-schedule.json').read_text());assert schedule['capture']['started_ns']<=schedule['generator_admission_ns']<schedule['capture']['end_ns'] and schedule['capture']['end_ns']+300_000_000<=t.deadline
assert schedule['receive_window_ms']==20000 and schedule['ack_window_s']==10
passed=grade['status'].startswith('PASS_') and history is not None and s['status']=='PASS_FINITE_KD09_PRESSURE_AND_ATTACHED_RECOVERY'
if not passed:assert s['status']=='FAIL','Runtime incorrectly passed inconsistent pressure'
assert history is not None and history['port']==0 and history['rows'][-1]['event']&4
assert s['first_reject']==history['rows'][-1] and s['history_rows']==len(history['rows'])
from kd09_recovery_interval import validate
from kd09_attached_recovery_budget import PROBE_BUDGET_NS
recovery=json.loads((c/'attached-recovery.json').read_text())
calibration=json.loads((c/'recovery-calibration.json').read_text())
assert recovery['status']=='PASS_TWO_FRAME_ATTACHED_RECOVERY_BEFORE_ACK'
assert recovery['interval']==validate(b_raw,json.loads((c/'recovery-final-kd9.json').read_text()),history)
for phase,r in [('calibration',calibration),('recovery',recovery['probe'])]:
 assert r['phase']==phase and r['owned']==t.owned and r['status']=='PASS_TWO_ATTACHED_L2_PROBES'
 assert 0<=r['ended_ns']-r['started_ns']<=PROBE_BUDGET_NS and len(r['cases'])==2
 for src,case in zip(('enp23s0','enp25s0'),r['cases']):
  assert case['source']==src and case['destination']=='enp21s0' and case['size_without_fcs']==60
  assert len(bytes.fromhex(case['sent_hex']))==60 and case['received_hex']==[case['sent_hex']]
assert recovery['calibration']['cases']==calibration['cases']
assert recovery['finished_ns']<=recovery['admission']['latest_phase_finish_ns']==t.deadline+8_700_000_000
assert calibration['ended_ns']<t.deadline<=recovery['probe']['started_ns']<recovery['finished_ns']
release=json.loads((p/'lease-release.json').read_text());assert release['local_reacquire'] and release['remote_session_closed'] and not (p/'remaining-processes.txt').read_text().strip()
post_ready=json.loads((o/'final-ready.json').read_text());assert post_ready['status']=='PASS_FRESH_READY_WINDOW'
post_capture=json.loads((o/Path(post_ready['windows'][-1]['capture']).name).read_text())
post_raw=raw_window(post_capture,9)[-1]
teardown=diagnostics_delta(b_raw,post_raw)
result=dict(post_cleanup_diagnostics=teardown,attached_recovery=recovery,status='PASS_REPLAYED_FINITE_PRESSURE_AND_ATTACHED_RECOVERY' if passed else 'FAIL_REPLAYED_PRESSURE_WITH_DIAGNOSTICS',grade=grade,streams=streams,rx_delta=rx,tx_delta=tx,history_observation=observation,history=history,diagnostics=diag,history_schedule=schedule,rx_spacing_observation=rx_observation,leases_released=True,scope='One finite requested80kpps/source pressure, fixed native/ACK windows; not calibrated wire pacing or resolution of intermittent historical loss')
(p/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'])
