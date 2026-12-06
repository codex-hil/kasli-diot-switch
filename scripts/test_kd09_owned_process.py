"""Real local child processes/private pipes, no network/device access."""
import os,sys,tempfile,time,unittest
from kd09_owned_process import OwnedProcess
class Process(unittest.TestCase):
 def launch(self,code):
  self.lease=tempfile.TemporaryFile();self.p=OwnedProcess([sys.executable,'-u','-c',code],self.lease.fileno());self.addCleanup(self.lease.close);self.addCleanup(self.p.close);return self.p
 def test_native_ack_byte(self):
  p=self.launch("import os; print('READY'); assert os.read(int(os.environ['KASLI_AFXDP_TEARDOWN_FD']),1)==b'A'; print('DONE')")
  self.assertEqual(p.line(time.monotonic_ns()+1_000_000_000),'READY');p.ack();self.assertEqual(p.line(time.monotonic_ns()+1_000_000_000),'DONE');self.assertEqual(p.child.wait(timeout=1),0)
  with self.assertRaises(ValueError):p.ack()
 def test_deadline_and_owned_kill(self):
  p=self.launch('import time; time.sleep(10)')
  with self.assertRaises(TimeoutError):p.line(time.monotonic_ns()+50_000_000)
  self.assertTrue(p.close());self.assertIsNotNone(p.child.poll())
 def test_crash_eof(self):
  p=self.launch('raise SystemExit(7)')
  with self.assertRaises(EOFError):p.line(time.monotonic_ns()+1_000_000_000)
  self.assertEqual(p.child.wait(timeout=1),7)
 def test_partial_line(self):
  p=self.launch("import sys;sys.stdout.write('PARTIAL');sys.stdout.flush()")
  with self.assertRaises(EOFError):p.line(time.monotonic_ns()+1_000_000_000)
 def test_stderr_drained(self):
  p=self.launch("import sys;sys.stderr.write('x'*32000);print('READY')")
  self.assertEqual(p.line(time.monotonic_ns()+1_000_000_000),'READY');p.child.wait(timeout=1)
if __name__=='__main__':unittest.main()
