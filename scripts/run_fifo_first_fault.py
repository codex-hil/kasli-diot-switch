#!/usr/bin/env python3
"""Bounded instrumented baseline in private cached-library copies (Dell only)."""
import hashlib,json,os,shutil,signal,subprocess,tempfile,time
from pathlib import Path
from make_fifo_reject_observer import detailed as architecture_only
active=[]
def run_owned(command, **kwargs):
 p=subprocess.Popen(command,start_new_session=True,**kwargs)
 active.append(p)
 try:
  p.wait()
  return p
 finally:
  if p.poll() is None:
   os.killpg(p.pid,signal.SIGTERM)
   try:p.wait(timeout=3)
   except subprocess.TimeoutExpired:
    os.killpg(p.pid,signal.SIGKILL);p.wait()
  active.remove(p)
def interrupted(signum, frame):
 raise SystemExit(128+signum)
signal.signal(signal.SIGTERM,interrupted)
signal.signal(signal.SIGINT,interrupted)
r=Path(__file__).resolve().parents[1]
out=r/'evidence/fifo-first-fault-v3-2026-10-23';out.mkdir(exist_ok=False)
g=r/'tools/root/usr/bin/ghdl-llvm';d=r/'evidence/ghdl-llvm-fast'
env=dict(os.environ,LD_LIBRARY_PATH=str(r/'tools/root/usr/lib/x86_64-linux-gnu'),LIBRARY_PATH=str(r/'tools/root/usr/lib/x86_64-linux-gnu'))
report={'scope':'Production FIFO first unsafe-state snapshot; functional RAM, not wired to CSR/UART or hardware qualified','cases':{}}
with tempfile.TemporaryDirectory(prefix='fifo-cause-') as tmp:
 work=Path(tmp)/'work';shutil.copytree(d/'work',work)
 flags=['--std=93c','-frelaxed','--ieee=synopsys','-O2','--workdir='+str(work),'-P'+str(d/'ieee'),'-P'+str(d/'unisim')]
 with (out/'compile.log').open('w') as log:
  commands=[['-a',*flags,str(r/'adapters/satcat5/fifo_packet.vhd')]]
  for tb in ('fifo_reject_cause_tb','fifo_first_fault_tb','ingress_fifo_capacity_tb','fifo_metadata_capacity_tb'):
   commands += [['-a',*flags,str(r/'sim'/f'{tb}.vhd')],['-e',*flags,tb]]
  for args in commands:
   rc=run_owned(['timeout','30',str(g),*args],cwd=tmp,env=env,stdout=log,stderr=subprocess.STDOUT).returncode
   if rc:
    report.update(status='COMPILE_FAIL',compile_rc=rc);(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');raise SystemExit(rc)
 cases=[(f'first-fault-{m}','fifo_first_fault_tb',[f'-gMODE={m}'],'PASS first unsafe state qualification payload reset recovery') for m in range(8)]
 cases += [(f'cause-{m}','fifo_reject_cause_tb',[f'-gMODE={m}'],'PASS registered cause conservation classification revert reset recovery') for m in range(4)]
 cases += [('payload-data','ingress_fifo_capacity_tb',[],'PASS controlled stall2KiB'),('payload-metadata','fifo_metadata_capacity_tb',[],'PASS metadata capacity rejection')]
 for name,tb,args,marker in cases:
  with (out/(name+'.log')).open('w') as log:
   rc=run_owned(['timeout','30',str(Path(tmp)/tb),*args,'--assert-level=error','--stop-time=90us','--ieee-asserts=disable-at-0'],cwd=tmp,env=env,stdout=log,stderr=subprocess.STDOUT).returncode
  text=(out/(name+'.log')).read_text();passed=rc==0 and marker in text and 'All tests completed.' in text
  report['cases'][name]=dict(rc=rc,passed=passed)
  (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
  if not passed:break
report['status']='PASS' if len(report['cases'])==len(cases) and all(c['passed'] for c in report['cases'].values()) else 'FAIL_OR_INCOMPLETE'
(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report));raise SystemExit(0 if report['status']=='PASS' else 1)
