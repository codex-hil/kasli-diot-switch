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
out=r/'evidence/switch-fanin-pacing-v2-2026-10-24';out.mkdir(exist_ok=False)
g=r/'tools/root/usr/bin/ghdl-llvm';d=r/'evidence/ghdl-llvm-fast'
env=dict(os.environ,LD_LIBRARY_PATH=str(r/'tools/root/usr/lib/x86_64-linux-gnu'),LIBRARY_PATH=str(r/'tools/root/usr/lib/x86_64-linux-gnu'))
report={'scope':'Whole3switch W8/4KiB paced20k/40k and fabricated line-rate two-source bursts toport0;100MTUframes/source, actualNICMACs/syntheticIPv4UDP/FCS; noGTP/PCS/linkreset or actualwiretrace','cases':{}}
with tempfile.TemporaryDirectory(prefix='extended-rx-') as tmp:
 work=Path(tmp)/'work';shutil.copytree(d/'work',work)
 flags=['--std=93c','-frelaxed','--ieee=synopsys','-O2','--workdir='+str(work),'-P'+str(d/'ieee'),'-P'+str(d/'unisim')]
 adapters=sorted((r/'adapters/satcat5').glob('*.vhd'));override={f.name for f in adapters}
 files=[f for f in sorted((r/'reference/satcat5/src/vhdl/common').glob('*.vhd')) if f.name not in override]
 files+=adapters+sorted((r/'rtl').glob('*.vhd'))+[r/'sim'/f'{n}.vhd' for n in ('switch_fanin_pacing_tb',)]
 with (out/'compile.log').open('w') as log:
  commands=[['-i',*flags,*map(str,files)]]+[['-m',*flags,n] for n in ('switch_fanin_pacing_tb',)]
  commands += [['-a',*flags,str(r/'sim/dpram_fast.vhd')]]+[['-e',*flags,n] for n in ('switch_fanin_pacing_tb',)]
  for args in commands:
   rc=run_owned(['timeout','180',str(g),*args],cwd=tmp,env=env,stdout=log,stderr=subprocess.STDOUT).returncode
   if rc:
    report.update(status='COMPILE_FAIL',compile_rc=rc);(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');raise SystemExit(rc)
 cases=[(name,'switch_fanin_pacing_tb',[f'-gKBYTES=4',f'-gBURST={str(burst).lower()}',f'-gPHASE_NS={phase}',f'-gPERIOD_CYCLES={period}'],'6ms','PASS full3switch paced/burst fanin CRC parser FDB egress lifetime accounting') for name,burst,phase,period in [('paced20k-phase0',False,0,6250),('paced20k-phase3',False,3,6250),('paced40k-phase0',False,0,3125),('burst-line-phase3',True,3,1538)]]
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
