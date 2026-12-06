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
out=r/'evidence/rx-spacing-integration-v4-2026-10-25';out.mkdir(exist_ok=False)
g=r/'tools/root/usr/bin/ghdl-llvm';d=r/'evidence/ghdl-llvm-fast'
env=dict(os.environ,LD_LIBRARY_PATH=str(r/'tools/root/usr/lib/x86_64-linux-gnu'),LIBRARY_PATH=str(r/'tools/root/usr/lib/x86_64-linux-gnu'))
report={'toolchain':subprocess.check_output([str(g),'--version'],env=env,text=True),'scope':'Optional RX-spacing DEV9 bounded mailbox unit controls and full2-switch diagnostic on/off forwarding equivalence during source clock stop; functionalRAM, no physical timing/CDC/hardware qualification','cases':{}}
with tempfile.TemporaryDirectory(prefix='extended-rx-') as tmp:
 work=Path(tmp)/'work';shutil.copytree(d/'work',work)
 flags=['--std=93c','-frelaxed','--ieee=synopsys','-O2','--workdir='+str(work),'-P'+str(d/'ieee'),'-P'+str(d/'unisim')]
 adapters=sorted((r/'adapters/satcat5').glob('*.vhd'));override={f.name for f in adapters}
 files=[f for f in sorted((r/'reference/satcat5/src/vhdl/common').glob('*.vhd')) if f.name not in override]
 files+=adapters+sorted((r/'rtl').glob('*.vhd'))+[r/'sim'/f'{n}.vhd' for n in ('rx_spacing_cfgbank_tb','rx_spacing_system_tb')]
 report['source_sha256']={str(f.relative_to(r)):hashlib.sha256(f.read_bytes()).hexdigest() for f in files+[r/'sim/dpram_fast.vhd',Path(__file__)]}
 report['source_baseline']='db00fd6 plus guarded-event monitor'
 with (out/'compile.log').open('w') as log:
  commands=[['-i',*flags,*map(str,files)]]+[['-m',*flags,n] for n in ('rx_spacing_cfgbank_tb','rx_spacing_system_tb')]
  commands += [['-a',*flags,str(r/'sim/dpram_fast.vhd')]]+[['-e',*flags,n] for n in ('rx_spacing_cfgbank_tb','rx_spacing_system_tb')]
  for args in commands:
   rc=run_owned(['timeout','180',str(g),*args],cwd=tmp,env=env,stdout=log,stderr=subprocess.STDOUT).returncode
   if rc:
    report.update(status='COMPILE_FAIL',compile_rc=rc);(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');raise SystemExit(rc)
 cases=[('cfgbank','rx_spacing_cfgbank_tb',[],'30us','PASS RX CSR24halves coherent/frozen,stopped-clock timeout,zero-on-invalid,busyreject,lateACK,cancel,recovery,strobe,address and globalreset'),('system','rx_spacing_system_tb',[],'80us','PASS full2switch passive on/off byte-cycle equivalence,CRC/FDB forwarding during RX0 stopped snapshot timeout,port isolation,late reply rejection,lifetime preservation/recovery')]
 from concurrent.futures import ThreadPoolExecutor,as_completed
 def trial(case):
  name,tb,args,stop,marker=case;started=time.monotonic()
  with (out/(name+'.log')).open('w') as log:
   rc=run_owned(['timeout','900',str(Path(tmp)/tb),*args,'--assert-level=error','--stop-time='+stop,'--ieee-asserts=disable-at-0','--unbuffered'],cwd=tmp,env=env,stdout=log,stderr=subprocess.STDOUT).returncode
  text=(out/(name+'.log')).read_text();passed=rc==0 and marker in text and 'All tests completed.' in text
  return name,dict(rc=rc,passed=passed,wall_s=time.monotonic()-started)
 with ThreadPoolExecutor(max_workers=4) as pool:
  for future in as_completed([pool.submit(trial,case) for case in cases]):
   name,result=future.result();report['cases'][name]=result
   (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
report['status']='PASS' if len(report['cases'])==len(cases) and all(c['passed'] for c in report['cases'].values()) else 'FAIL_OR_INCOMPLETE'
(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report));raise SystemExit(0 if report['status']=='PASS' else 1)
