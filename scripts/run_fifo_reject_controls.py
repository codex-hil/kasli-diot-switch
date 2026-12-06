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
out=r/'evidence/fifo-reject-controls-v1-2026-10-23'
out.mkdir(exist_ok=False)
g=r/'tools/root/usr/bin/ghdl-llvm';d=r/'evidence/ghdl-llvm-fast'
env=dict(os.environ,LD_LIBRARY_PATH=str(r/'tools/root/usr/lib/x86_64-linux-gnu'),LIBRARY_PATH=str(r/'tools/root/usr/lib/x86_64-linux-gnu'))
source=(r/'adapters/satcat5/fifo_packet.vhd').read_text();clone=architecture_only(source)
(out/'fifo_packet_observed.vhd').write_text(clone)
report={'scope':'Controlled data versus metadata rejection; functional RAM, no hardware proof','cases':{},'source_sha256':hashlib.sha256(source.encode()).hexdigest(),'clone_sha256':hashlib.sha256(clone.encode()).hexdigest()}
with tempfile.TemporaryDirectory(prefix='fifo-observed-baseline-') as tmp:
 work=Path(tmp)/'work';shutil.copytree(d/'work',work)
 flags=['--std=93c','-frelaxed','--ieee=synopsys','-O2','--workdir='+str(work),'-P'+str(d/'ieee'),'-P'+str(d/'unisim')]
 with (out/'compile.log').open('w') as log:
  for args in [['-a',*flags,str(r/'adapters/satcat5/switch_core.vhd')],['-a',*flags,str(r/'rtl/switch_system.vhd')],['-a',*flags,str(out/'fifo_packet_observed.vhd')],['-a',*flags,str(r/'sim/ingress_fifo_capacity_tb.vhd')],['-e',*flags,'ingress_fifo_capacity_tb'],['-a',*flags,str(r/'sim/fifo_metadata_capacity_tb.vhd')],['-e',*flags,'fifo_metadata_capacity_tb']]:
   result=run_owned(['timeout','30',str(g),*args],cwd=tmp,env=env,stdout=log,stderr=subprocess.STDOUT)
   if result.returncode:
    report['status']='COMPILE_FAIL';report['compile_rc']=result.returncode
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');raise SystemExit(result.returncode)
 with (out/'reject-control.log').open('w') as log:
  rc=run_owned(['timeout','30',str(Path(tmp)/'ingress_fifo_capacity_tb'),'--assert-level=error','--stop-time=65us','--ieee-asserts=disable-at-0'],cwd=tmp,env=env,stdout=log,stderr=subprocess.STDOUT).returncode
 text=(out/'reject-control.log').read_text()
 assert rc==0 and 'PASS controlled stall2KiB' in text and text.count('FIFO_REJECT ')==1 and "data_safe='0' packet_safe='1'" in text,'Reject classification control failed'
 report['reject_control']='PASS_DATA_CAPACITY_REJECTION_AND_RECOVERY'

 with (out/'metadata-control.log').open('w') as log:
  rc=run_owned(['timeout','30',str(Path(tmp)/'fifo_metadata_capacity_tb'),'--assert-level=error','--stop-time=30us','--ieee-asserts=disable-at-0'],cwd=tmp,env=env,stdout=log,stderr=subprocess.STDOUT).returncode
 text=(out/'metadata-control.log').read_text()
 passed=rc==0 and 'PASS metadata capacity rejection' in text and "data_safe='1' packet_safe='0'" in text and "data_safe='0'" not in text
 report.update(status='PASS' if passed else 'FAIL',metadata_rejects=text.count('FIFO_REJECT '),metadata_rc=rc)
(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report));raise SystemExit(0 if report['status']=='PASS' else 1)
