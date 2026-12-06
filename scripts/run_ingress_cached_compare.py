#!/usr/bin/env python3
"""Two independent bounded64-frame simulations under one Dell build lease."""
import hashlib,json,os,signal,subprocess,time,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1];d=root/'evidence/ghdl-llvm-fast';out=root/'evidence/ingress-clock-tagged64-2026-10-22';out.mkdir(exist_ok=False)
children=[]
def stop_owned():
 for child in children:
  if child.poll() is None:
   try:os.killpg(child.pid,signal.SIGTERM)
   except ProcessLookupError:pass
 for child in children:
  try:child.wait(timeout=3)
  except subprocess.TimeoutExpired:
   try:os.killpg(child.pid,signal.SIGKILL)
   except ProcessLookupError:pass
   child.wait()
def run_owned(command,check=False,**kwargs):
 child=subprocess.Popen(command,start_new_session=True,**kwargs);children.append(child)
 try:rc=child.wait()
 finally:
  if child.poll() is None:stop_owned()
 if check and rc:raise subprocess.CalledProcessError(rc,command)
 return subprocess.CompletedProcess(command,rc)
def cancelled(signum,frame):raise SystemExit(128+signum)
signal.signal(signal.SIGTERM,cancelled);signal.signal(signal.SIGINT,cancelled)
env=dict(os.environ,LD_LIBRARY_PATH=str(root/'tools/root/usr/lib/x86_64-linux-gnu'))
# Revalidate the exact current functional memory model before elaboration.
with (out/'model-validation.log').open('w') as log:
 result=run_owned([sys.executable,'scripts/test_memory_model.py'],cwd=root,stdout=log,stderr=subprocess.STDOUT)
if result.returncode or 'PASS word-wide' not in (out/'model-validation.log').read_text():raise SystemExit('Model validation failed')
g=root/'tools/root/usr/bin/ghdl-llvm'
f=['--std=93c','-frelaxed','--ieee=synopsys','-O2','-P'+str(d/'ieee'),'--workdir='+str(d/'work'),'-P'+str(d/'unisim')]
with (out/'compile.log').open('w') as log:
 for args in [['-a',*f,str(root/'sim/dpram_fast.vhd')],['-a',*f,str(root/'sim/switch_ingress_clock_tb.vhd')],['-e',*f,'switch_ingress_clock_tb']]:
  run_owned([str(g),*args],cwd=d,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
negative=['timeout','60',str(d/'switch_ingress_clock_tb'),'-gIBUF_KBYTES=2','-gFRAMES=64','-gFAULT_DUP=true','--assert-level=error','--stop-time=2ms','--ieee-asserts=disable-at-0','--unbuffered']
with (out/'duplicate-negative.log').open('w') as log:
 result=run_owned(negative,cwd=d,env=env,stdout=log,stderr=subprocess.STDOUT)
if result.returncode!=1 or 'Duplicate sequence detected' not in (out/'duplicate-negative.log').read_text():raise SystemExit('Expected duplicate rejection not proven')
assert all(c.poll() is not None for c in children)
children.clear() # Positionalcase indexing must not include completed setup/control commands.
logs=[];starts=[];cases={}
try:
 for size in (2,4):
  log=(out/(str(size)+'k.log')).open('w');logs.append(log);starts.append(time.monotonic())
  command=['timeout','240',str(d/'switch_ingress_clock_tb'),'-gIBUF_KBYTES='+str(size),'-gFRAMES=64','--assert-level=error','--stop-time=2ms','--ieee-asserts=disable-at-0','--unbuffered']
  children.append(subprocess.Popen(command,cwd=d,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True))
 for index,size in enumerate((2,4)):
  rc=children[index].wait();logs[index].flush();text=(out/(str(size)+'k.log')).read_text()
  passed=rc==0 and 'All tests completed.' in text and 'PASS tagged sequence order/duplicates and payload/FCS on all3outputs' in text and all('ASYNC counts port='+str(n)+' received=64 expected=64' in text for n in range(3))
  cases[str(size)]=dict(rc=rc,status='PASS_FUNCTIONAL' if passed else 'FAIL_OR_INCOMPLETE',wall_observed_s=time.monotonic()-starts[index])
finally:
 stop_owned()
 for f in logs:f.close()
report=dict(negative_control='PASS_EXPECTED_DUPLICATE_REJECTION',status='PASS_BOTH_TAGGED64' if len(cases)==2 and all(c['status']=='PASS_FUNCTIONAL' for c in cases.values()) else 'FAIL_OR_INCOMPLETE',cases=cases,frames_per_source=64,source_count=3,total_test_frames_per_case=192,scope='Tagged per-source sequence/order/duplicate/payload/FCS oracle, freshly UNISIM-validated functional RAM; noPCS/timing/resource/hardwarecause proof',hashes={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [root/'sim/dpram_fast.vhd',root/'sim/switch_ingress_clock_tb.vhd',root/'rtl/switch_system.vhd']})
(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
raise SystemExit(0 if report['status']=='PASS_BOTH_TAGGED64' else 1)
