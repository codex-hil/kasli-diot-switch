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
out=r/'evidence/rx-spacing-unit-v4-2026-10-25';out.mkdir(exist_ok=False)
g=r/'tools/root/usr/bin/ghdl-llvm';d=r/'evidence/ghdl-llvm-fast'
env=dict(os.environ,LD_LIBRARY_PATH=str(r/'tools/root/usr/lib/x86_64-linux-gnu'),LIBRARY_PATH=str(r/'tools/root/usr/lib/x86_64-linux-gnu'))
report=dict(status='RUNNING',source_baseline='db00fd6 plus event-guard monitor/bench',scope='Source-domain passive raw GMII spacing monitor and coherent generic mailbox unit tests; no integration/CSR/UART/hardware or physical CDC signoff',toolchain=subprocess.check_output([str(g),'--version'],env=env,text=True),source_sha256={str(p.relative_to(r)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (r/'rtl/rx_spacing_monitor.vhd',r/'rtl/diagnostic_snapshot.vhd',r/'sim/rx_spacing_monitor_tb.vhd',r/'sim/rx_spacing_snapshot_tb.vhd',Path(__file__))},cases={})
with tempfile.TemporaryDirectory(prefix='fifo-cause-') as tmp:
 work=Path(tmp)/'work';work.mkdir()
 flags=['--std=93c','-frelaxed','--ieee=synopsys','-O2','--workdir='+str(work),'-P'+str(d/'ieee'),'-P'+str(d/'unisim')]
 with (out/'compile.log').open('w') as log:
  commands=[['-a',*flags,str(r/f)] for f in ('rtl/diagnostic_snapshot.vhd','rtl/rx_spacing_monitor.vhd','sim/rx_spacing_monitor_tb.vhd','sim/rx_spacing_snapshot_tb.vhd')]+[['-e',*flags,tb] for tb in ('rx_spacing_monitor_tb','rx_spacing_snapshot_tb')]
  for args in commands:
   rc=run_owned(['timeout','30',str(g),*args],cwd=tmp,env=env,stdout=log,stderr=subprocess.STDOUT).returncode
   if rc:
    report.update(status='COMPILE_FAIL',compile_rc=rc);(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');raise SystemExit(rc)
 cases=[('directed','rx_spacing_monitor_tb',[],'PASS reduced timer overflow/recovery and stopped-clock global reset. All tests completed.'),('snapshot-stress','rx_spacing_snapshot_tb',[],'PASS coherent snapshots while source counters change. All tests completed.')]
 for name,tb,args,marker in cases:
  with (out/(name+'.log')).open('w') as log:
   rc=run_owned(['timeout','45',str(Path(tmp)/tb),*args,'--assert-level=error','--stop-time=2ms','--ieee-asserts=disable-at-0'],cwd=tmp,env=env,stdout=log,stderr=subprocess.STDOUT).returncode
  text=(out/(name+'.log')).read_text();passed=rc==0 and marker in text and 'All tests completed.' in text
  report['cases'][name]=dict(rc=rc,passed=passed)
  (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
  if not passed:break
report['status']='PASS' if len(report['cases'])==len(cases) and all(c['passed'] for c in report['cases'].values()) else 'FAIL_OR_INCOMPLETE'
(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report));raise SystemExit(0 if report['status']=='PASS' else 1)
