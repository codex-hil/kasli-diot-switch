import tempfile,unittest,sys
from pathlib import Path
from afxdp_background_process import BackgroundProcess
class Child(unittest.TestCase):
 def test_ready_then_invalid_output_reaped(self):
  with tempfile.TemporaryDirectory() as d:
   code="import pathlib,time,json; p=pathlib.Path("+repr(d)+"); (p/'background-ready.json').write_text(json.dumps(dict(ready_monotonic_ns=time.monotonic_ns()))); time.sleep(.15); (p/'background.json').write_text('{}')"
   child=BackgroundProcess([sys.executable,'-c',code],None,d,ready_timeout_s=1,finish_timeout_s=1)
   child.start()
   with self.assertRaises(ValueError):child.finish(1,2)
   self.assertIsNotNone(child.process.poll());self.assertTrue(child.cancel())
 def test_timeout_and_earlyexit(self):
  for code in ('import time; time.sleep(10)','raise SystemExit(1)'):
   with tempfile.TemporaryDirectory() as d:
    c=BackgroundProcess([sys.executable,'-c',code],None,d,ready_timeout_s=.1,finish_timeout_s=.1)
    with self.assertRaises((TimeoutError,RuntimeError)):c.start()
    self.assertIsNotNone(c.process.poll());self.assertTrue(c.cancel())
 def test_stale_and_unbounded(self):
  with tempfile.TemporaryDirectory() as d:
   (Path(d)/'background-ready.json').write_text('{}')
   with self.assertRaises(ValueError):BackgroundProcess(['unused'],None,d).start()
   with self.assertRaises(ValueError):BackgroundProcess([],None,d,finish_timeout_s=36)
if __name__=='__main__':unittest.main()
