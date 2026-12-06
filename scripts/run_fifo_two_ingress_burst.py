#!/usr/bin/env python3
"""Bounded instrumented baseline in private cached-library copies (Dell only)."""
import hashlib,json,os,shutil,signal,subprocess,tempfile,time
from pathlib import Path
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
out=r/'evidence/fifo-two-ingress-burst-v1-2026-10-25';out.mkdir(exist_ok=False)
g=r/'tools/root/usr/bin/ghdl-llvm';d=r/'evidence/ghdl-llvm-fast'
env=dict(os.environ,LD_LIBRARY_PATH=str(r/'tools/root/usr/lib/x86_64-linux-gnu'),LIBRARY_PATH=str(r/'tools/root/usr/lib/x86_64-linux-gnu'))
report={'source_sha256':{str(p.relative_to(r)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (r/'rtl/fifo_event_trace.vhd',r/'adapters/satcat5/fifo_packet.vhd',r/'sim/fifo_two_ingress_burst_tb.vhd',Path(__file__))},'scope':'Two synthetic byte-rate-limited GbE streams via actual ingress FIFOs and packet arbiter to4KiB egress; same mean20kpps/source; no forced consumerstall, functional RAM, not fullMAC/PCS/fabric or EKF arrival replay','cases':{}}
with tempfile.TemporaryDirectory(prefix='fifo-cause-') as tmp:
 work=Path(tmp)/'work';shutil.copytree(d/'work',work)
 flags=['--std=93c','-frelaxed','--ieee=synopsys','-O2','--workdir='+str(work),'-P'+str(d/'ieee'),'-P'+str(d/'unisim')]
 with (out/'compile.log').open('w') as log:
  commands=[['-a',*flags,str(r/'rtl/fifo_event_trace.vhd')],['-a',*flags,str(r/'adapters/satcat5/fifo_packet.vhd')],['-a',*flags,str(r/'reference/satcat5/src/vhdl/common/packet_round_robin.vhd')]]
  for tb in ('fifo_two_ingress_burst_tb',):
   commands += [['-a',*flags,str(r/'sim'/f'{tb}.vhd')],['-e',*flags,tb]]
  for args in commands:
   rc=run_owned(['timeout','30',str(g),*args],cwd=tmp,env=env,stdout=log,stderr=subprocess.STDOUT).returncode
   if rc:
    report.update(status='COMPILE_FAIL',compile_rc=rc);(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');raise SystemExit(rc)
 cases=[(f'batch{batch}-phase{phase}','fifo_two_ingress_burst_tb',[f'-gBATCH={batch}',f'-gPHASE_NS={phase}'],'PASS twoGbE ingress FIFOs arbiter egress payload order conservation') for batch in (1,2,4,10) for phase in (0,3,7)]
 for name,tb,args,marker in cases:
  with (out/(name+'.log')).open('w') as log:
   rc=run_owned(['timeout','90',str(Path(tmp)/tb),*args,'--assert-level=error','--stop-time=6ms','--ieee-asserts=disable-at-0'],cwd=tmp,env=env,stdout=log,stderr=subprocess.STDOUT).returncode
  text=(out/(name+'.log')).read_text();passed=rc==0 and marker in text and 'All tests completed.' in text
  report['cases'][name]=dict(rc=rc,passed=passed)
  (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
  if not passed:break
report['status']='PASS' if len(report['cases'])==len(cases) and all(c['passed'] for c in report['cases'].values()) else 'FAIL_OR_INCOMPLETE'
(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report));raise SystemExit(0 if report['status']=='PASS' else 1)
