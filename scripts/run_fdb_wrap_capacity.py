#!/usr/bin/env python3
"""Bounded instrumented baseline in private cached-library copies (Dell only)."""
import hashlib,json,os,shutil,signal,subprocess,tempfile,time
from pathlib import Path
from make_fifo_observer import architecture_only
from make_mac_observer import architecture_only as mac_architecture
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
out=r/'evidence/fdb-wrap-capacity-v1-2026-10-23'
out.mkdir(exist_ok=False)
g=r/'tools/root/usr/bin/ghdl-llvm';d=r/'evidence/ghdl-llvm-fast'
env=dict(os.environ,LD_LIBRARY_PATH=str(r/'tools/root/usr/lib/x86_64-linux-gnu'),LIBRARY_PATH=str(r/'tools/root/usr/lib/x86_64-linux-gnu'))
report={'scope':'Focused 64-entry FDB fill/update/eviction; functional RAM and original UNISIM; no hardware proof','cases':{}}
ram_source=(r/'reference/satcat5/src/vhdl/xilinx/7series_mem.vhd').read_text()
context=ram_source[:ram_source.index('entity dpram is')].rsplit('library ieee;',1)[1]
arch=ram_source.split('architecture xilinx of dpram is',1)[1].split('end xilinx;',1)[0]
(out/'dpram_reference.vhd').write_text('library ieee;'+context+'architecture xilinx_reference of dpram is'+arch+'end xilinx_reference;\n')
for label,reference,use_wrap in (('plru-control',False,False),('wrap-functional',False,True),('wrap-unisim',True,True)):
 with tempfile.TemporaryDirectory(prefix='fdb-capacity-') as tmp:
  work=Path(tmp)/'work';shutil.copytree(d/'work',work)
  flags=['--std=93c','-frelaxed','--ieee=synopsys','-O2','--workdir='+str(work),'-P'+str(d/'ieee'),'-P'+str(d/'unisim')]
  commands=[]
  if reference:commands.append(['-a',*flags,str(out/'dpram_reference.vhd')])
  commands += [['-a',*flags,str(r/'sim/fdb_wrap_capacity_tb.vhd')],['-e',*flags,'fdb_wrap_capacity_tb']]
  with (out/(label+'-compile.log')).open('w') as log:
   for args in commands:
    result=run_owned(['timeout','30',str(g),*args],cwd=tmp,env=env,stdout=log,stderr=subprocess.STDOUT)
    if result.returncode:
     report['status']='COMPILE_FAIL';report['compile_rc']=result.returncode
     (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');raise SystemExit(result.returncode)
  start=time.monotonic();path=out/(label+'.log')
  with path.open('w') as log:
   result=run_owned(['timeout','120',str(Path(tmp)/'fdb_wrap_capacity_tb'),'-gUSE_WRAP='+str(use_wrap).lower(),'--assert-level=error','--stop-time=100us','--ieee-asserts=disable-at-0','--unbuffered'],cwd=tmp,env=env,stdout=log,stderr=subprocess.STDOUT)
  text=path.read_text()
  if not use_wrap:passed=result.returncode==1 and 'Insertion slot not advanced key=2 slot=0 expected=1' in text
  else:passed=result.returncode==0 and all(marker in text for marker in ('PASS all64 entries retained','PASS duplicate payload update without allocation','PASS oldest insertion eviction and remaining62 entries retained','All FDB capacity tests completed.'))
  report['cases'][label]=dict(rc=result.returncode,passed=passed,wall_s=time.monotonic()-start)
  report['status']='IN_PROGRESS';(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
  if not passed:break
report['status']='PASS_CAPACITY_AND_EXPECTED_PLRU_REJECTION' if len(report['cases'])==3 and all(c['passed'] for c in report['cases'].values()) else 'FAIL_OR_INCOMPLETE'
(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report));raise SystemExit(0 if report['status']=='PASS_CAPACITY_AND_EXPECTED_PLRU_REJECTION' else 1)
