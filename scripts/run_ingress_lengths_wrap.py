#!/usr/bin/env python3
"""Bounded instrumented baseline in private cached-library copies (Dell only)."""
import hashlib,json,os,shutil,signal,subprocess,tempfile,time
from pathlib import Path
from make_fifo_observer import architecture_only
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
out=r/'evidence/ingress-lengths-wrap-v1-2026-10-23'
out.mkdir(exist_ok=False)
g=r/'tools/root/usr/bin/ghdl-llvm';d=r/'evidence/ghdl-llvm-fast'
env=dict(os.environ,LD_LIBRARY_PATH=str(r/'tools/root/usr/lib/x86_64-linux-gnu'),LIBRARY_PATH=str(r/'tools/root/usr/lib/x86_64-linux-gnu'))
source=(r/'adapters/satcat5/fifo_packet.vhd').read_text();clone=architecture_only(source)
(out/'fifo_packet_observed.vhd').write_text(clone)
core=(r/'adapters/satcat5/switch_core.vhd').read_text()
context=core[:core.index('entity switch_core is')].rsplit('library ieee;',1)[1]
body=core.split('architecture switch_core of switch_core is',1)[1].rsplit('end switch_core;',1)[0]
body=body.replace('MAC_TABLE_SIZE  => MAC_TABLE_SIZE,','MAC_TABLE_SIZE  => MAC_TABLE_SIZE,\n    CACHE_POLICY    => work.tcam_constants.TCAM_REPL_WRAP,')
(out/'switch_core_wrap.vhd').write_text('library ieee;'+context+'architecture switch_core_wrap of switch_core is'+body+'end switch_core_wrap;\n')
report={'scope':'TEST-ONLY WRAP policy, functional RAM, mixed lengths and two phases; no hardware/resource/timing proof','cases':{},'source_sha256':hashlib.sha256(source.encode()).hexdigest(),'clone_sha256':hashlib.sha256(clone.encode()).hexdigest()}
with tempfile.TemporaryDirectory(prefix='fifo-observed-baseline-') as tmp:
 work=Path(tmp)/'work';shutil.copytree(d/'work',work)
 flags=['--std=93c','-frelaxed','--ieee=synopsys','-O2','--workdir='+str(work),'-P'+str(d/'ieee'),'-P'+str(d/'unisim')]
 with (out/'compile.log').open('w') as log:
  for args in [['-a',*flags,str(out/'switch_core_wrap.vhd')],['-a',*flags,str(out/'fifo_packet_observed.vhd')],['-a',*flags,str(r/'sim/switch_ingress_lengths_tb.vhd')],['-e',*flags,'switch_ingress_lengths_tb']]:
   result=run_owned(['timeout','30',str(g),*args],cwd=tmp,env=env,stdout=log,stderr=subprocess.STDOUT)
   if result.returncode:
    report['status']='COMPILE_FAIL';report['compile_rc']=result.returncode
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');raise SystemExit(result.returncode)
 for label,size,phase,negative,delay in (("negative",2,0,True,0),("2p0",2,0,False,0),("4p0",4,0,False,0),("2p1",2,1,False,0),("4p1",4,1,False,0)):
  start=time.monotonic();path=out/f'{label}.log'
  with path.open('w') as log:
   result=run_owned(['timeout','120',str(Path(tmp)/'switch_ingress_lengths_tb'),f'-gIBUF_KBYTES={size}','-gFRAMES=16','-gBACKGROUND=true',f'-gPHASE_SET={phase}',f'-gWARMUP_DELAY_US={delay}',f'-gFAULT_DUP={str(negative).lower()}','--assert-level=error','--stop-time=350us','--stop-delta=10000','--ieee-asserts=disable-at-0','--unbuffered'],cwd=tmp,env=env,stdout=log,stderr=subprocess.STDOUT)
  text=path.read_text()
  if label=='startup-control':passed=result.returncode==1 and 'Unexpected unicast length port=2 seq=0 observed_body=64 expected_body=65 source_last=1' in text
  elif negative:passed=result.returncode==1 and 'Duplicate sequence detected' in text
  else:passed=result.returncode==0 and 'PASS mixed lengths phases unicast/broadcast order and payload/FCS' in text and 'All tests completed.' in text and 'FIFO_CREDITS ' in text and all(f'ASYNC counts port={n} received=16 expected=16' in text and f'BACKGROUND counts port={n} received={0 if n==0 else 6}' in text for n in range(3))
  report['cases'][label]={'warmup_delay_us':delay,'ibuf_kbytes':size,'phase_set':phase,'expected_duplicate_rejection':negative,'rc':result.returncode,'wall_s':time.monotonic()-start,'passed':passed,'credit_reports':text.count('FIFO_CREDITS '),'stall_reports':text.count('FIFO_STALL ')}
  report['status']='IN_PROGRESS';(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
  if not passed:break
report['status']='PASS' if len(report['cases'])==5 and all(c['passed'] for c in report['cases'].values()) else 'FAIL_OR_INCOMPLETE'
(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report));raise SystemExit(0 if report['status']=='PASS' else 1)
