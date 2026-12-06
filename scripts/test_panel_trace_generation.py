#!/usr/bin/env python3
"""Explicit KD08 generation and frozen KD07 identity; no hardware access."""
import subprocess,sys,re
from pathlib import Path
r=Path(__file__).resolve().parents[1];cmd=[sys.executable,str(r/'gateware/panel_diagnostic.py')]
flags=['--switch','--counters','--reject-counters','--first-fault','--tx-overflow','--tx-reject','--tx-progress','--switch-width','8','--ingress-kbytes','4']
subprocess.run(cmd+flags,check=True,capture_output=True)
old=r/'evidence/panel3-switch-progress-ib4-v1-2026-10-24/source_snapshot/build/panel3-switch-progress-ib4-w8';current=r/'build/panel3-switch-progress-v1-w8-ib4'
for f in old.iterdir():
 if f.suffix in ('.v','.init'):assert f.read_bytes()==(current/f.name).read_bytes(),f.name
for port in range(3):
 subprocess.run(cmd+flags+['--trace-port',str(port)],check=True,capture_output=True)
 text=(r/f'build/panel3-switch-trace-v1-p{port}-w8-ib4/panel_diagnostic.v').read_text()
 assert re.search(r'\.TRACE_PORT\([^)]*d'+str(port)+r'\)',text)
 assert ".TX_PROGRESS_DIAGNOSTICS(1'd1)" in text
for args in ([x for x in flags if x!='--tx-progress']+['--trace-port','0'],flags[:-4]+['--switch-width','4','--trace-port','0'],flags+['--trace-port','3']):
 p=subprocess.run(cmd+args,capture_output=True,text=True);assert p.returncode==2,p.stderr
print('PASS KD08 ports0/1/2 explicit generation, missingprogress/wrongwidth/badport rejection, frozen KD07 Verilog/ROM identity')
