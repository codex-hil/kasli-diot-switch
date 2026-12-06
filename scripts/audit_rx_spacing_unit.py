#!/usr/bin/env python3
"""Replay standalone monitor evidence; do not grant subsystem/CDC/timing signoff."""
import hashlib,json,re
from pathlib import Path
r=Path(__file__).resolve().parents[1]
p=r/'evidence/rx-spacing-unit-v2-2026-10-25';s=json.loads((p/'summary.json').read_text())
assert s['status']=='PASS' and set(s['cases'])=={'directed','snapshot-stress'}
for name,digest in s['source_sha256'].items():
 f=p/'source_snapshot'/name
 if not f.exists():f=r/name
 assert hashlib.sha256(f.read_bytes()).hexdigest()==digest,name
markers=('PASS nine exact interval/threshold boundaries and coherent snapshots','PASS lengths, oversize saturation, first/middle/termination errors and idle error isolation','PASS async invalidation, held/coalesced episode, stopped clock and fragment resynchronization','PASS reduced timer overflow/recovery and stopped-clock global reset. All tests completed.')
d=(p/'directed.log').read_text();assert all(m in d for m in markers)
x=(p/'snapshot-stress.log').read_text();assert 'PASS coherent snapshots while source counters change. All tests completed.' in x
snapshots,frames,pairs=map(int,re.search(r'SNAPSHOTS count=(\d+) frames=(\d+) pairs=(\d+)',x).groups());assert snapshots>=20 and (frames,pairs)==(200,199)
assert all(c==dict(rc=0,passed=True) for c in s['cases'].values())
for name in ('directed.log','snapshot-stress.log'):assert '(assertion failure)' not in (p/name).read_text()
initial=r/'evidence/rx-spacing-unit-v1-2026-10-25';old=json.loads((initial/'summary.json').read_text());assert old['status']=='PASS'
for name,digest in old['source_sha256'].items():assert hashlib.sha256((initial/'source_snapshot'/name).read_bytes()).hexdigest()==digest
q=r/'evidence/rx-spacing-synth-v1-2026-10-25';inputs=json.loads((q/'inputs.json').read_text())
for name,digest in inputs['files'].items():assert hashlib.sha256((q/name).read_bytes()).hexdigest()==digest
assert (q/'rx_spacing_monitor.vhd').read_bytes()==(p/'source_snapshot/rtl/rx_spacing_monitor.vhd').read_bytes()
assert int((q/'remote.exit').read_text())==0
text=(q/'utilization.rpt').read_text();assert 'xc7a200tffg1156-3' in text and 'Synthesized' in text
resources={name:int(re.search(r'\| '+re.escape(label)+r'\s*\|\s*(\d+)\s*\|',text)[1]) for name,label in [('lut','Slice LUTs*'),('ff','Slice Registers'),('bram36_tiles','Block RAM Tile'),('dsp','DSPs'),('bufg','BUFGCTRL'),('mmcm','MMCME2_ADV'),('pll','PLLE2_ADV')]}
log=(q/'vivado.log').read_text();assert 'ERROR:' not in log and 'CRITICAL WARNING:' not in log
warnings=[line for line in log.splitlines() if line.startswith('WARNING:')]
allowed={'Synth 8-3917','Netlist 29-101','Timing 38-242'}
assert all(re.search(r'\[([^]]+)\]',line)[1] in allowed for line in warnings)
result=dict(status='PASS_STANDALONE_UNIT_AND_SYNTHESIS_NOT_INTEGRATED',hardware_access=False,toolchain=s['toolchain'],source_baseline=s['source_baseline'],tests=dict(directed='PASS',coherent_snapshots=snapshots,source_frames=frames,interval_pairs=pairs,initial_v1_preserved=True),synthesis=dict(toolchain='Vivado2025.2',fpga='xc7a200tffg1156-3',configuration='one standalone monitor,1526 raw bytes,64-bit interval, no CSR/mailbox',resources=resources,warnings=warnings,scope='Synthesis only; no routed timing, CDC/physical reset/CE review or subsystem resource qualification'),word_order=['raw_eofs','length_match_no_rx_error','valid_interval_pairs','gap_lt_2000','gap_lt_3125','gap_lt_5000','gap_lt_6250','raw_error_frames','pairing_invalidations','minimum_gap_or_all_ones','timer_expiries','flags_armed_minvalid_hold_waitidle'],limits=['No CRC or source-MAC validation','Counters wrap64bit; invalidations coalesce held/overlapping causes','Minimum is lifetime context, not trial attribution','Generic mailbox has no intrinsic stopped-clock timeout; integration must bound/cancel requests','Async pairing invalidation and its status/counter fanout require integrated physical review before hardware'])
(p/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status']);print(json.dumps(resources))
