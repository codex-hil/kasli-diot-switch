#!/usr/bin/env python3
"""Bounded progress probes using previously validated cached functional libraries."""
import json,os,subprocess,time
from pathlib import Path
r=Path(__file__).resolve().parents[1];d=r/'evidence/ghdl-llvm-fast';out=r/'evidence/ingress-clock-shared-profile-2026-10-22';out.mkdir(exist_ok=False)
g=r/'tools/root/usr/bin/ghdl-llvm';env=dict(os.environ,LD_LIBRARY_PATH=str(r/'tools/root/usr/lib/x86_64-linux-gnu'),LIBRARY_PATH=str(r/'tools/root/usr/lib/x86_64-linux-gnu'))
f=['--std=93c','-frelaxed','--ieee=synopsys','-O2','-P'+str(d/'ieee'),'--workdir='+str(d/'work'),'-P'+str(d/'unisim')]
with (out/'compile.log').open('w') as log:
 for args in [['-a',*f,str(r/'sim/dpram_fast.vhd')],['-a',*f,str(r/'sim/switch_ingress_clock_tb.vhd')],['-e',*f,'switch_ingress_clock_tb']]:subprocess.run([str(g),*args],cwd=d,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
report=dict(status='PROFILE_IN_PROGRESS',scope='Cached functional RAM, not hardware proof',cases={})
for stop in ('1us','20us'):
 log=out/(stop+'.log');start=time.monotonic()
 with log.open('w') as stream:result=subprocess.run(['timeout','30',str(d/'switch_ingress_clock_tb'),'-gIBUF_KBYTES=2','-gFRAMES=16','--assert-level=error','--stop-time='+stop,'--stop-delta=10000','--ieee-asserts=disable-at-0','--unbuffered'],cwd=d,env=env,stdout=stream,stderr=subprocess.STDOUT)
 report['cases'][stop]=dict(rc=result.returncode,wall_s=time.monotonic()-start,log=log.name)
 (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
 if result.returncode:report['status']='PROFILE_STOPPED_ON_INCOMPLETE';break
else:report['status']='PROFILE_COMPLETED_STOP_TIMES_NOT_FORWARDING_SIGNOFF'
(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
