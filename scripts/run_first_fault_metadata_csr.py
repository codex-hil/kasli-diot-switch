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
out=r/'evidence/first-fault-metadata-csr-v2-2026-10-23';out.mkdir(exist_ok=False)
g=r/'tools/root/usr/bin/ghdl-llvm';d=r/'evidence/ghdl-llvm-fast'
env=dict(os.environ,LD_LIBRARY_PATH=str(r/'tools/root/usr/lib/x86_64-linux-gnu'),LIBRARY_PATH=str(r/'tools/root/usr/lib/x86_64-linux-gnu'))
report={'scope':'Real FIFO first-fault metadata plus8event counters, concurrent snapshot phases and legacy/extended/first-fault switch modes; functional RAM, no UART/hardware qualification','cases':{}}
with tempfile.TemporaryDirectory(prefix='extended-rx-') as tmp:
 work=Path(tmp)/'work';shutil.copytree(d/'work',work)
 flags=['--std=93c','-frelaxed','--ieee=synopsys','-O2','--workdir='+str(work),'-P'+str(d/'ieee'),'-P'+str(d/'unisim')]
 adapters=sorted((r/'adapters/satcat5').glob('*.vhd'));override={f.name for f in adapters}
 files=[f for f in sorted((r/'reference/satcat5/src/vhdl/common').glob('*.vhd')) if f.name not in override]
 files+=adapters+sorted((r/'rtl').glob('*.vhd'))+[r/'sim'/f'{n}.vhd' for n in ('fifo_fault_metadata_csr_tb','switch_directed_tb','switch_extended_diag_tb','switch_first_fault_diag_tb')]
 with (out/'compile.log').open('w') as log:
  commands=[['-i',*flags,*map(str,files)]]+[['-m',*flags,n] for n in ('fifo_fault_metadata_csr_tb','switch_directed_tb','switch_extended_diag_tb','switch_first_fault_diag_tb')]
  commands += [['-a',*flags,str(r/'sim/dpram_fast.vhd')]]+[['-e',*flags,n] for n in ('fifo_fault_metadata_csr_tb','switch_directed_tb','switch_extended_diag_tb','switch_first_fault_diag_tb')]
  for args in commands:
   rc=run_owned(['timeout','180',str(g),*args],cwd=tmp,env=env,stdout=log,stderr=subprocess.STDOUT).returncode
   if rc:
    report.update(status='COMPILE_FAIL',compile_rc=rc);(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');raise SystemExit(rc)
 cases=[(f'concurrent-phase-{phase}','fifo_fault_metadata_csr_tb',['-gMODE=0',f'-gDST_PHASE_NS={phase}'],'65us','PASS real FIFO coherent eight counters plus first-fault metadata CSR') for phase in range(8)]
 cases += [(f'cause-meta-{m}','fifo_fault_metadata_csr_tb',[f'-gMODE={m}'],'65us','PASS real FIFO coherent eight counters plus first-fault metadata CSR') for m in (1,2,3)]
 cases += [(name,tb,['-gP=3','-gW=8'],'300us','All tests completed.') for name,tb in [('legacy-switch','switch_directed_tb'),('kd03-switch','switch_extended_diag_tb'),('first-fault-switch','switch_first_fault_diag_tb')]]
 for name,tb,args,stop,marker in cases:
  with (out/(name+'.log')).open('w') as log:
   rc=run_owned(['timeout','60',str(Path(tmp)/tb),*args,'--assert-level=error','--stop-time='+stop,'--ieee-asserts=disable-at-0'],cwd=tmp,env=env,stdout=log,stderr=subprocess.STDOUT).returncode
  text=(out/(name+'.log')).read_text();passed=rc==0 and marker in text and 'All tests completed.' in text
  report['cases'][name]=dict(rc=rc,passed=passed)
  (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
  if not passed:break
report['status']='PASS' if len(report['cases'])==len(cases) and all(c['passed'] for c in report['cases'].values()) else 'FAIL_OR_INCOMPLETE'
(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report));raise SystemExit(0 if report['status']=='PASS' else 1)
