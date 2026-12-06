"""Frozen copy/dry runner/context refusal; no hardware commands."""
import fcntl,hashlib,os,runpy,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from prepare_kd09_contention_long import prepare,ROOT
from kd09_contention_long_backend import NATIVE_SHA
class Deployment(unittest.TestCase):
 def test_freeze_relocate_dry_and_overwrite(self):
  with tempfile.TemporaryDirectory() as t:
   out=Path(t)/'frozen';m=prepare(out);d=out/'deploy'
   self.assertEqual((m['trial_frames'],m['generated_test_frames'],m['repetitions']),(1600000,1604002,1))
   self.assertEqual(m['files']['afxdp_rx_contention_long'],NATIVE_SHA)
   for n,h in m['files'].items():self.assertEqual(hashlib.sha256((d/n).read_bytes()).hexdigest(),h)
   r=subprocess.run([sys.executable,str(d/'run.py')],capture_output=True,text=True,timeout=5)
   self.assertEqual(r.returncode,0);self.assertIn('Dry run',r.stdout);self.assertFalse((d/'results').exists())
   with self.assertRaises(FileExistsError):prepare(out)
 def test_changed_frozen_file_rejected_before_device(self):
  with tempfile.TemporaryDirectory() as t:
   out=Path(t)/'frozen';prepare(out);d=out/'deploy'
   (d/'scripts/kd09_contention_contract.py').write_text('tampered')
   original=Path.read_text
   def read(p,*a,**kw):
    if str(p)=='/etc/hostname':return 'CODEX-HIL-STATION1'
    if str(p).startswith('/sys/'):raise RuntimeError('Device access before rejection')
    return original(p,*a,**kw)
   with patch.object(sys,'argv',[str(d/'run.py'),'--execute']),patch.object(os,'geteuid',return_value=0),patch.object(os,'readlink',return_value='/home/codex-hil/.cache/kasli-diot-usb1-1.lock'),patch.object(fcntl,'flock'),patch.object(os,'chdir'),patch.object(Path,'read_text',read):
    with self.assertRaisesRegex(ValueError,'Frozen file hash mismatch'):runpy.run_path(str(d/'run.py'),run_name='__main__')
 def test_context_refusal_before_any_device(self):
  runner=ROOT/'scripts/kd09_contention_long_runner.py'
  for gate in ('lease','host'):
   def read(p,*args,**kwargs):
    if str(p)=='/etc/hostname':return 'WRONG_HOST'
    raise RuntimeError('Unexpected context I/O')
   with patch.object(sys,'argv',[str(runner),'--execute']),patch.object(os,'geteuid',return_value=0),patch.object(os,'readlink',return_value='wrong' if gate=='lease' else '/home/codex-hil/.cache/kasli-diot-usb1-1.lock'),patch.object(fcntl,'flock'),patch.object(os,'chdir'),patch.object(Path,'read_text',read):
    with self.assertRaises(AssertionError):runpy.run_path(str(runner),run_name='__main__')
if __name__=='__main__':unittest.main()
