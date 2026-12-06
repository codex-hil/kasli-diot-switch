"""Offline immutable bundle, CLI admission and closed stage checks."""
import ast,fcntl,hashlib,json,os,runpy,subprocess,sys,tempfile
from pathlib import Path
from unittest.mock import patch
from prepare_kd09_single import prepare,ROOT,NATIVE
runner=ROOT/'scripts/kd09_single_runner.py'
with tempfile.TemporaryDirectory() as t:
 out=Path(t)/'bundle';m=prepare(out);d=out/'deploy'
 assert m['profile']=='kd09-single-1s-20k' and m['offered_frames']==20000 and m['repetitions']==1 and not m['fpga_programming']
 assert m['native_deadline_seconds']==20 and m['software_ack_guard_seconds']==9 and m['background_limit']==16
 for n,h in m['files'].items():assert hashlib.sha256((d/n).read_bytes()).hexdigest()==h
 for n,h in NATIVE.items():assert m['files'][n]==h
 assert not list(d.glob('*.bit'))
 s=(d/'run.py').read_text();ast.parse(s)
 for gate in ('SingleBackend','CLEANUP_UNKNOWN_RETAIN_LEASES',"source_proof(proofs[src],src,dst,9)","fcntl.flock(0,fcntl.LOCK_EX|fcntl.LOCK_NB)"):assert gate in s
 assert "('enp23s0',)" in s and "'kd09-single-5s-20k'" not in s
 r=subprocess.run([sys.executable,str(d/'run.py')],capture_output=True,text=True,timeout=5)
 assert r.returncode==0 and 'Dry run' in r.stdout and not (d/'results').exists()
 try:prepare(out)
 except FileExistsError:pass
 else:raise AssertionError('Overwrite admitted')
for gate in ('lease','host'):
 def read(path,*a,**kw):
  if str(path)=='/etc/hostname':return 'WRONG_HOST'
  raise AssertionError('Unexpected pre-I/O read: '+str(path))
 with patch.object(sys,'argv',[str(runner),'--execute']),patch.object(os,'geteuid',return_value=0),patch.object(os,'readlink',return_value='wrong' if gate=='lease' else '/home/codex-hil/.cache/kasli-diot-usb1-1.lock'),patch.object(fcntl,'flock'),patch.object(Path,'read_text',read):
  try:runpy.run_path(str(runner),run_name='__main__')
  except AssertionError as e:assert 'Unexpected' not in str(e)
  else:raise AssertionError('Bad context admitted')
print('PASS frozen pins,one-stage1s,immutable outputs,dryrun withoutI/O,wronglease/host rejection; nohardware')
