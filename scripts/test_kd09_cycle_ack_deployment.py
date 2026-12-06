import fcntl,hashlib,os,runpy,subprocess,sys,tempfile
from pathlib import Path
from unittest.mock import patch
from prepare_kd09_cycle_ack_fixed import prepare,ROOT,NATIVE
runner=ROOT/'scripts/kd09_cycle_settling_runner.py'
with tempfile.TemporaryDirectory() as t:
 out=Path(t)/'frozen';m=prepare(out);d=out/'deploy'
 assert m['ack_phase']=='pending-versus-acknowledged-v3'
 assert m['baseline_admission']=='bounded-preload-settling-v2' and m['max_preload_captures']==4
 assert m['generated_test_frames']==2406000 and m['trial_frames']==2400000 and m['background_limit']==16 and m['repetitions']==1 and not m['fpga_programming']
 for n,h in m['files'].items():assert hashlib.sha256((d/n).read_bytes()).hexdigest()==h
 for n,h in NATIVE.items():assert m['files'][n]==h
 s=(d/'run.py').read_text()
 assert 'panel_pktgen_calibrate' not in s and 'run_afxdp_single' not in s and 'source_proof' not in s
 assert 'ProfiledCollector' in s and 'QuietObserver' in s and 'CycleStage' in s and 'CLEANUP_UNKNOWN_RETAIN_LEASES' in s and "'--version','9'" in s
 r=subprocess.run([sys.executable,str(d/'run.py')],capture_output=True,text=True,timeout=5);assert r.returncode==0 and 'Dry run' in r.stdout and not (d/'results').exists()
 try:prepare(out)
 except FileExistsError:pass
 else:raise AssertionError('Existingpackage overwritten')
for gate in ('lease','host'):
 def read(p,*a,**kw):
  if str(p)=='/etc/hostname':return 'WRONG_HOST'
  raise AssertionError('Unexpected I/O')
 with patch.object(sys,'argv',[str(runner),'--execute']),patch.object(os,'geteuid',return_value=0),patch.object(os,'readlink',return_value='wrong' if gate=='lease' else '/home/codex-hil/.cache/kasli-diot-usb1-1.lock'),patch.object(fcntl,'flock'),patch.object(Path,'read_text',read):
  try:runpy.run_path(str(runner),run_name='__main__')
  except AssertionError as e:assert 'Unexpected' not in str(e)
  else:raise AssertionError('Badcontextadmitted')
print('PASS frozen ACKfixed boundedsettling cyclicV2stage,hashpins,dryrun,overwrite/wronglease/host refusals; nohardware')
