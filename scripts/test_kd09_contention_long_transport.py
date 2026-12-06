"""Actual child/pipe/EOF controls; generated stdout is synthetic, no HW."""
import json,os,sys,time,unittest
from kd09_contention_long_transport import Transport
import test_kd09_contention_long_components as native_fixture

class Pipes(unittest.TestCase):
 def command(self,fault):
  rows=native_fixture.rows()
  if fault=='count':rows[0]['expected']=100
  code="import os,time,sys\n"
  code+="print('OWNERSHIP_CANDIDATE 42 5',flush=True)\nprint('RX_DEADLINE_NS '+str(time.monotonic_ns()+100000000),flush=True)\nprint('READY_ZERO_COPY',flush=True)\n"
  code+="time.sleep(.1)\nprint('RX_FINISHED_ATTACHED',flush=True)\n"
  code+="assert os.read(int(os.environ['KASLI_AFXDP_TEARDOWN_FD']),1)==b'A'\n"
  code+='\n'.join('print('+repr(json.dumps(r))+',flush=True)' for r in rows)+'\n'
  if fault=='trailing':code+="print('trailing',flush=True)\n"
  if fault=='stderr':code+="print('error',file=sys.stderr,flush=True)\n"
  if fault=='exit':code+='sys.exit(1)\n'
  return [sys.executable,'-c',code]
 def run_case(self,fault=None):
  fd=os.open(os.devnull,os.O_RDONLY);t=Transport()
  try:
   ready=t.start(self.command(fault),fd,time.monotonic_ns()+2000000000)
   self.assertEqual(t.finished()['owned'],42)
   t.ack(42,ready['deadline_ns']+8700000000)
   return t.results()
  finally:self.assertTrue(t.cancel());os.close(fd)
 def test_positive(self):self.assertEqual(self.run_case()['enp25s0']['unique'],440000)
 def test_bad_child(self):
  for fault in ('count','trailing','stderr','exit'):
   with self.subTest(fault=fault),self.assertRaises(ValueError):self.run_case(fault)
 def test_early_wrong_late_ack_and_cancel(self):
  fd=os.open(os.devnull,os.O_RDONLY);t=Transport()
  try:
   r=t.start(self.command(None),fd,time.monotonic_ns()+2000000000)
   with self.assertRaises(ValueError):t.ack(42,r['deadline_ns']+8700000000)
   t.finished()
   with self.assertRaises(ValueError):t.ack(43,r['deadline_ns']+8700000000)
   with self.assertRaises(ValueError):t.ack(42,time.monotonic_ns()-1)
  finally:self.assertTrue(t.cancel());os.close(fd)
 def test_failed_start_cleanup(self):
  fd=os.open(os.devnull,os.O_RDONLY);t=Transport()
  try:
   with self.assertRaises(FileNotFoundError):t.start(['/nonexistent/kd09-probe'],fd,time.monotonic_ns()+1000000000)
   self.assertTrue(t.cancel())
  finally:os.close(fd)
if __name__=='__main__':unittest.main()
