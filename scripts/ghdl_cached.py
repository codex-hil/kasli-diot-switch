#!/usr/bin/env python3
import os,subprocess
from pathlib import Path
r=Path(__file__).resolve().parents[1];out=r/'evidence/register-interface-test';out.mkdir(exist_ok=True)
t=r/'tools/root/usr';g=t/'bin/ghdl-llvm'
e=dict(os.environ,LD_LIBRARY_PATH=str(t/'lib/x86_64-linux-gnu'),LIBRARY_PATH=str(t/'lib/x86_64-linux-gnu'))
def run(a):
 p=subprocess.run([str(g),*a],cwd=out,env=e,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
 if p.returncode: print(p.stdout,flush=True);p.check_returncode()
 return p.stdout
flags=['--std=93c','-frelaxed','--ieee=synopsys','-O2',
 '--workdir='+str(r/'evidence/ghdl-llvm/work'),
 '-P'+str(r/'evidence/ghdl-llvm/ieee'),'-P'+str(r/'evidence/ghdl-llvm/unisim')]
