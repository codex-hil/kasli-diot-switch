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
out=r/'evidence/ingress-burst-phase-v1-2026-10-23'
out.mkdir(exist_ok=False)
g=r/'tools/root/usr/bin/ghdl-llvm';d=r/'evidence/ghdl-llvm-fast'
env=dict(os.environ,LD_LIBRARY_PATH=str(r/'tools/root/usr/lib/x86_64-linux-gnu'),LIBRARY_PATH=str(r/'tools/root/usr/lib/x86_64-linux-gnu'))
source=(r/'adapters/satcat5/fifo_packet.vhd').read_text();clone=architecture_only(source)
(out/'fifo_packet_observed.vhd').write_text(clone)
report={'scope':'Four selected start-offset pairs, 16 maximum frames/source, no extra pacing plus six broadcasts, 2/4KiB; functional RAM, not physical schedule replay','cases':{},'source_sha256':hashlib.sha256(source.encode()).hexdigest(),'clone_sha256':hashlib.sha256(clone.encode()).hexdigest()}
with tempfile.TemporaryDirectory(prefix='fifo-observed-baseline-') as tmp:
 work=Path(tmp)/'work';shutil.copytree(d/'work',work)
 flags=['--std=93c','-frelaxed','--ieee=synopsys','-O2','--workdir='+str(work),'-P'+str(d/'ieee'),'-P'+str(d/'unisim')]
 with (out/'compile.log').open('w') as log:
  for args in [['-a',*flags,str(r/'adapters/satcat5/switch_core.vhd')],['-a',*flags,str(r/'rtl/switch_system.vhd')],['-a',*flags,str(out/'fifo_packet_observed.vhd')],['-a',*flags,str(r/'sim/ingress_fifo_capacity_tb.vhd')],['-e',*flags,'ingress_fifo_capacity_tb'],['-a',*flags,str(r/'sim/switch_ingress_burst_phase_tb.vhd')],['-e',*flags,'switch_ingress_burst_phase_tb']]:
   result=run_owned(['timeout','30',str(g),*args],cwd=tmp,env=env,stdout=log,stderr=subprocess.STDOUT)
   if result.returncode:
    report['status']='COMPILE_FAIL';report['compile_rc']=result.returncode
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');raise SystemExit(result.returncode)
 with (out/'reject-control.log').open('w') as log:
  rc=run_owned(['timeout','30',str(Path(tmp)/'ingress_fifo_capacity_tb'),'--assert-level=error','--stop-time=65us','--ieee-asserts=disable-at-0'],cwd=tmp,env=env,stdout=log,stderr=subprocess.STDOUT).returncode
 text=(out/'reject-control.log').read_text()
 assert rc==0 and 'PASS controlled stall2KiB' in text and text.count('FIFO_REJECT ')==1 and "data_safe='0' packet_safe='1'" in text,'Reject classification control failed'
 report['reject_control']='PASS_DATA_CAPACITY_REJECTION_AND_RECOVERY'
 cases=[('negative',2,0,0,True)]+[(f'{size}k-{p1}-{p2}',size,p1,p2,False) for size in (2,4) for p1,p2 in ((0,0),(190,380),(380,190),(768,768))]
 for label,size,p1,p2,negative in cases:
  background=True;frames=16
  start=time.monotonic();path=out/f'{label}.log'
  with path.open('w') as log:
   result=run_owned(['timeout','60',str(Path(tmp)/'switch_ingress_burst_phase_tb'),f'-gIBUF_KBYTES={size}',f'-gFRAMES={frames}',f'-gBACKGROUND={str(background).lower()}',f'-gFAULT_BG_DUP={str(negative).lower()}','--assert-level=error',f'-gSTART1_CYCLES={p1}',f'-gSTART2_CYCLES={p2}','--stop-time=430us','--stop-delta=10000','--ieee-asserts=disable-at-0','--unbuffered'],cwd=tmp,env=env,stdout=log,stderr=subprocess.STDOUT)
  text=path.read_text()
  if negative:passed=result.returncode==1 and 'Duplicate broadcast detected' in text
  else:passed=result.returncode==0 and 'PASS mixed tagged unicast/broadcast order and payload/FCS' in text and 'All tests completed.' in text and 'FIFO_CREDITS ' in text and all(f'ASYNC counts port={n} received={frames} expected={frames}' in text for n in range(3))
  report['cases'][label]={'ibuf_kbytes':size,'start1_cycles':p1,'start2_cycles':p2,'reject_reports':text.count('FIFO_REJECT '),'rc':result.returncode,'wall_s':time.monotonic()-start,'passed':passed,'credit_reports':text.count('FIFO_CREDITS '),'stall_reports':text.count('FIFO_STALL ')}
  report['status']='IN_PROGRESS';(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
  if not passed:break
report['status']='PASS' if len(report['cases'])==len(cases) and all(c['passed'] for c in report['cases'].values()) else 'FAIL_OR_INCOMPLETE'
(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report));raise SystemExit(0 if report['status']=='PASS' else 1)
