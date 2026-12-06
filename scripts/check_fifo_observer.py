#!/usr/bin/env python3
"""Compile observer clone in an isolated library; not a forwarding test."""
import hashlib,json,os,shutil,subprocess,tempfile
from pathlib import Path
from make_fifo_observer import instrument
r=Path(__file__).resolve().parents[1]
out=r/'evidence/fifo-observer-compile-2026-10-22'
out.mkdir(exist_ok=False)
source=(r/'adapters/satcat5/fifo_packet.vhd').read_text()
clone=instrument(source)
(out/'fifo_packet_observed.vhd').write_text(clone)
g=r/'tools/root/usr/bin/ghdl-llvm'
d=r/'evidence/ghdl-llvm-fast'
env=dict(os.environ,LD_LIBRARY_PATH=str(r/'tools/root/usr/lib/x86_64-linux-gnu'),LIBRARY_PATH=str(r/'tools/root/usr/lib/x86_64-linux-gnu'))
with tempfile.TemporaryDirectory(prefix='fifo-observer-') as tmp:
    work=Path(tmp)/'work'
    shutil.copytree(d/'work',work)
    flags=['--std=93c','-frelaxed','--ieee=synopsys','-O2','--workdir='+str(work),'-P'+str(d/'ieee'),'-P'+str(d/'unisim')]
    with (out/'compile.log').open('w') as log:
        result=subprocess.run(['timeout','30',str(g),'-a',*flags,str(out/'fifo_packet_observed.vhd')],cwd=tmp,env=env,stdout=log,stderr=subprocess.STDOUT)
report=dict(status='COMPILE_PASS' if result.returncode==0 else 'COMPILE_FAIL',returncode=result.returncode,scope='Syntax/type analysis only; no simulation or hardware evidence',source_sha256=hashlib.sha256(source.encode()).hexdigest(),clone_sha256=hashlib.sha256(clone.encode()).hexdigest())
(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
raise SystemExit(result.returncode)
