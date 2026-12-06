"""Executor plus real local child/private ACK; synthetic telemetry/generator.
No AF_XDP, hardware or network activity.
"""
import json,sys,tempfile,time,unittest
from test_kd09_single_executor import Backend
from kd09_owned_process import OwnedProcess
from kd09_single_executor import execute
from kd09_sustained_contract import plan
class ProcessBackend(Backend):
 def __init__(self,fault=None):super().__init__(fault);self.transport=None;self.lease=tempfile.TemporaryFile()
 def start_receiver(self,p,proof):
  self.calls.append('start')
  seq=dict(sequence_status='PASS_SEQUENCES',expected=20000,unique=20000,missing=0,duplicates=1 if self.fault=='duplicate' else 0,reordered=0,invalid_sequence=0,foreign=0,wrong_source=0,malformed_frames=0)
  final=dict(status='PASS_RX_PROBE',stage='pre_detach_snapshot',zero_copy=True,statistics_valid=True,cleanup_ok=True,packets=20000,bytes=20000*1514,malformed=0,rx_dropped=0,rx_invalid_descs=0,rx_ring_full=0)
  code="import os,time\nprint('OWNERSHIP_CANDIDATE 42 5',flush=True)\n"
  if self.fault=='startup_crash':code+='raise SystemExit(9)\n'
  code+="print('RX_DEADLINE_NS 20000000000',flush=True)\nprint('READY_ZERO_COPY',flush=True)\nprint('RX_FINISHED_ATTACHED',flush=True)\nassert os.read(int(os.environ['KASLI_AFXDP_TEARDOWN_FD']),1)==b'A'\n"
  code+='print('+repr(json.dumps(seq))+',flush=True)\n'
  if self.fault=='result_hang':code+='time.sleep(10)\n'
  code+='print('+repr(json.dumps(final))+',flush=True)\n'
  self.transport=OwnedProcess([sys.executable,'-u','-c',code],self.lease.fileno())
  return [self.transport.line(time.monotonic_ns()+1_000_000_000) for _ in range(3)]
 def wait_finished(self):self.time=20_000_000_000;return self.transport.line(time.monotonic_ns()+1_000_000_000)
 def write_private_ack(self,owner):super().write_private_ack(owner);self.transport.ack()
 def receive_results(self):
  rows=[self.transport.line(time.monotonic_ns()+200_000_000) for _ in range(2)]
  return rows,self.transport.child.wait(timeout=1)
 def cleanup_owned(self):self.calls.append('cleanup');return self.transport.close()
 def cancel_owned(self):
  self.calls.append('cancel');return self.transport is None or self.transport.close()
 def close(self):
  if self.transport:self.transport.close()
  self.lease.close()
class Coupled(unittest.TestCase):
 def test_phases(self):
  for fault in (None,'startup_crash','result_hang','duplicate','counter','foreign'):
   b=ProcessBackend(fault)
   try:
    if fault:
     with self.subTest(fault=fault),self.assertRaises((ValueError,RuntimeError,EOFError,TimeoutError)):execute(plan('kd09-single-1s-20k'),b)
     self.assertNotIn('save',b.calls)
    else:self.assertEqual(execute(plan('kd09-single-1s-20k'),b)['count'],20000)
    self.assertTrue(b.transport is None or b.transport.child.poll() is not None)
   finally:b.close()
if __name__=='__main__':unittest.main()
