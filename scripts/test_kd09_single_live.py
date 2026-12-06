"""Real SingleBackend methods + local fake native child; no device/network I/O."""
import json,os,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
from kd09_single_live import SingleBackend
from kd09_sustained_contract import plan
class LiveMethods(unittest.TestCase):
 def exercise(self,fault=None):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);native=root/'native';count=20000
   seq=dict(sequence_status='PASS_SEQUENCES',expected=count,unique=count,missing=0,duplicates=0,reordered=0,invalid_sequence=0,foreign=0,wrong_source=0,malformed_frames=0)
   final=dict(status='PASS_RX_PROBE',stage='pre_detach_snapshot',zero_copy=True,statistics_valid=True,cleanup_ok=True,packets=count,bytes=count*1514,malformed=0,rx_dropped=0,rx_invalid_descs=0,rx_ring_full=0)
   code="#!/usr/bin/env python3\nimport os,time\nprint('OWNERSHIP_CANDIDATE 42 5',flush=True)\nprint('RX_DEADLINE_NS 20000000000',flush=True)\nprint('READY_ZERO_COPY',flush=True)\nprint('RX_FINISHED_ATTACHED',flush=True)\nassert os.read(int(os.environ['KASLI_AFXDP_TEARDOWN_FD']),1)==b'A'\n"
   code+='print('+repr(json.dumps(seq))+',flush=True)\nprint('+repr(json.dumps(final))+',flush=True)\n'
   if fault=='trailing':code+="print('EXTRA',flush=True)\n"
   if fault=='partial':code+="print('PARTIAL',end='',flush=True)\n"
   native.write_text(code);native.chmod(0o700)
   with tempfile.TemporaryFile() as lease:
    b=SingleBackend(plan('kd09-single-1s-20k'),native,root/'out',lease.fileno(),root/'proof');b.empty=lambda:True;b.inspect=lambda:dict(ifindex=5,prog_id=42,drv_prog_id=42,skb_prog_id=0,hw_prog_id=0)
    # Synthetic native timebase only; transport deadlines use real monotonic clock.
    b.now=time.monotonic_ns
    try:
     lines=b.start_receiver(b.p,dict(queue=1,ifindex=5,source_bank=2));self.assertEqual(len(lines),3)
     self.assertEqual(b.owner(),42)
     b.now=lambda:20_000_000_000
     # FINISHED already buffered; _line returns it without waiting on fake clock.
     self.assertEqual(b.wait_finished(),'RX_FINISHED_ATTACHED')
     if fault=='owner':b.owner=lambda:99
     b.write_private_ack(42)
     b.now=time.monotonic_ns
     b.nic_before={'dummy':0};b.nic_after={'dummy':0}
     with patch('kd09_single_live.nic_delta',return_value={}):rows,rc=b.receive_results()
     self.assertEqual(rc,0);self.assertEqual(len(rows),2);self.assertTrue(b.cleanup_owned())
    finally:
     if b.receiver:b.receiver.close()
 def test_success(self):self.exercise()
 def test_rejections(self):
  for f in ('trailing','partial','owner'):
   with self.subTest(fault=f),self.assertRaises((ValueError,TimeoutError)):self.exercise(f)
 def test_5s_closed(self):
  with self.assertRaises(ValueError):SingleBackend(plan('kd09-single-5s-20k',reviewed_1s=True),'/does-not-exist','/does-not-exist',0,'/does-not-exist')
if __name__=='__main__':unittest.main()
