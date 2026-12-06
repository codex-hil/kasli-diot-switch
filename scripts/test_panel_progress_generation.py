#!/usr/bin/env python3
"""Opt-in KD07 generation and KD06 byte identity; no hardware access."""
import subprocess,sys
from pathlib import Path
r=Path(__file__).resolve().parents[1];cmd=[sys.executable,str(r/'gateware/panel_diagnostic.py')]
flags=['--switch','--counters','--reject-counters','--first-fault','--tx-overflow','--tx-reject','--switch-width','8','--ingress-kbytes','4']
subprocess.run(cmd+flags,check=True,capture_output=True)
old=r/'evidence/panel3-switch-txreject-ib4-v1-2026-10-24/source_snapshot/build/panel3-switch-txreject-ib4-w8'
for f in old.iterdir():
 if f.suffix in ('.v','.init'):assert f.read_bytes()==(r/'build/panel3-switch-txreject-v1-w8-ib4'/f.name).read_bytes(),f.name
subprocess.run(cmd+flags+['--tx-progress'],check=True,capture_output=True)
s=(r/'build/panel3-switch-progress-v1-w8-ib4/panel_diagnostic.v').read_text()
assert ".TX_PROGRESS_DIAGNOSTICS(1'd1)" in s
assert '.tx_reset_observed({pcs2_restart, pcs1_restart, pcs0_restart})' in s
for missing in ('--switch','--counters','--reject-counters','--first-fault','--tx-overflow','--tx-reject'):
 p=subprocess.run(cmd+[x for x in flags+['--tx-progress'] if x!=missing],capture_output=True,text=True)
 assert p.returncode==2 and 'requires' in p.stderr,missing
print('PASS KD06 Verilog/ROM byte identity; explicit KD07 opt-in and exact PCS restart tap; six missing-prerequisite rejections')
