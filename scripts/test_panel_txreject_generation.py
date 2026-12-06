#!/usr/bin/env python3
"""Legacy RTL/ROM identity and explicit KD06 opt-in; no hardware."""
import subprocess,sys
from pathlib import Path
r=Path(__file__).resolve().parents[1];command=[sys.executable,str(r/'gateware/panel_diagnostic.py')]
base=['--switch','--counters','--reject-counters','--first-fault','--switch-width','8','--ingress-kbytes','4']
for extra,generated,reference in [([], 'panel3-switch-firstfault-v1-w8-ib4','panel3-switch-firstfault-ib4-v1-2026-10-24/source_snapshot/build/panel3-switch-firstfault-ib4-w8'),(['--tx-overflow'],'panel3-switch-rxtx-v1-w8-ib4','panel3-switch-rxtx-ib4-v1-2026-10-24/source_snapshot/build/panel3-switch-rxtx-ib4-w8')]:
 subprocess.run(command+base+extra,check=True,capture_output=True)
 for f in (r/'evidence'/reference).iterdir():
  if f.suffix in ('.v','.init'):assert f.read_bytes()==(r/'build'/generated/f.name).read_bytes(),f.name
subprocess.run(command+base+['--tx-overflow','--tx-reject'],check=True,capture_output=True)
text=(r/'build/panel3-switch-txreject-v1-w8-ib4/panel_diagnostic.v').read_text()
assert '.TX_REJECT_DIAGNOSTICS(1\'d1)' in text
for missing in ('--switch','--counters','--reject-counters','--first-fault','--tx-overflow'):
 flags=[x for x in base+['--tx-overflow','--tx-reject'] if x!=missing]
 p=subprocess.run(command+flags,capture_output=True,text=True);assert p.returncode==2 and 'requires' in p.stderr
print('PASS KD04/KD05 Verilog+ROM byte identity, KD06 explicit opt-in and five missing-prerequisite rejections')
