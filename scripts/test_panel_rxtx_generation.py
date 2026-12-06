#!/usr/bin/env python3
"""Check default RTL compatibility against qualified KD04 snapshot, explicit opt-in."""
import subprocess,sys
from pathlib import Path
r=Path(__file__).resolve().parents[1]
base=[sys.executable,str(r/'gateware/panel_diagnostic.py')]
flags=['--switch','--counters','--reject-counters','--first-fault','--switch-width','8','--ingress-kbytes','4']
subprocess.run(base+flags,check=True,capture_output=True)
old=r/'evidence/panel3-switch-firstfault-ib4-v1-2026-10-24/source_snapshot/build/panel3-switch-firstfault-ib4-w8'
new=r/'build/panel3-switch-firstfault-v1-w8-ib4'
for p in old.iterdir():
 if p.suffix in ('.v','.init'):assert p.read_bytes()==(new/p.name).read_bytes(),p.name
subprocess.run(base+flags+['--tx-overflow'],check=True,capture_output=True)
s=(r/'build/panel3-switch-rxtx-v1-w8-ib4/panel_diagnostic.v').read_text()
assert '.TX_OVERFLOW_DIAGNOSTICS(1\'d1)' in s
for missing in ('--switch','--counters','--reject-counters','--first-fault'):
 args=[f for f in flags if f!=missing]
 p=subprocess.run(base+args+['--tx-overflow'],capture_output=True,text=True)
 assert p.returncode==2 and '--tx-overflow requires' in p.stderr
print('PASS default KD04 Verilog/ROM byte-identical to qualified snapshot, KD05 explicit opt-in, four missing-prerequisite rejections')
