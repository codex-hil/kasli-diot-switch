#!/usr/bin/env python3
"""Offline parameter regression; no FPGA tools or device access."""
import re,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
base=root/'build/panel3-switch-firstfault-v1-w8';wide=root/'build/panel3-switch-firstfault-v1-w8-ib4'
old=root/'evidence/panel3-switch-firstfault-v1-2026-10-23/source_snapshot/build/panel3-switch-firstfault-w8'
args=['--switch','--counters','--reject-counters','--first-fault','--switch-width','8']
for extra in ([],['--ingress-kbytes','4']):
 subprocess.run([sys.executable,str(root/'gateware/panel_diagnostic.py'),*args,*extra],cwd=root,check=True,capture_output=True,text=True)
assert (base/'panel_diagnostic.v').read_bytes()==(old/'panel_diagnostic.v').read_bytes()
new=(wide/'panel_diagnostic.v').read_bytes()
normalized,n=re.subn(rb'\s*\.IBUF_KBYTES\([^\n]+\),\n',b'\n',new)
assert n==1 and normalized==(base/'panel_diagnostic.v').read_bytes()
assert b".IBUF_KBYTES(3'd4)" in new
assert {p.name for p in base.glob('*.init')}=={p.name for p in wide.glob('*.init')}
for p in base.glob('*.init'):assert p.read_bytes()==(wide/p.name).read_bytes()==(old/p.name).read_bytes()
for invalid in (['--ingress-kbytes','4'],['--switch','--ingress-kbytes','8']):
 r=subprocess.run([sys.executable,str(root/'gateware/panel_diagnostic.py'),*invalid],cwd=root,capture_output=True,text=True)
 assert r.returncode==2
print('PASS default HDL+ROM byte-identical;4KiB only explicit IBUF_KBYTES4;two invalid CLI controls')
