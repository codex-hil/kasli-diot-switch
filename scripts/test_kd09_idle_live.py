"""Actual local fake child processes; synthetic observer result, no hardware."""
import json,tempfile,unittest
from pathlib import Path
from kd09_idle_live import IdleBackend
from kd09_idle_lifecycle import execute
class Local(unittest.TestCase):
 def case(self,fault=None):
  with tempfile.TemporaryDirectory() as tmp,tempfile.TemporaryFile() as lease:
   root=Path(tmp);native=root/'native'
   result=dict(status='PASS_RX_PROBE',stage='pre_detach_snapshot',zero_copy=True,statistics_valid=True,cleanup_ok=True,packets=0,bytes=0,malformed=0,rx_dropped=0,rx_invalid_descs=0,rx_ring_full=0)
   native.write_text("#!/usr/bin/env python3\nimport os,time\nassert __import__('sys').argv[1:]==['--execute','enp21s0','1','1000']\nprint('OWNERSHIP_CANDIDATE 42 5',flush=True)\nprint('RX_DEADLINE_NS '+str(time.monotonic_ns()+1000000000),flush=True)\nprint('READY_ZERO_COPY',flush=True)\ntime.sleep(1)\nprint('RX_FINISHED_ATTACHED',flush=True)\nassert os.read(int(os.environ['KASLI_AFXDP_TEARDOWN_FD']),1)==b'A'\nprint("+repr(json.dumps(result))+",flush=True)\n");native.chmod(0o700)
   observer=root/'kd09_passive_headers.py'
   observer.write_text("import argparse,json,time\nfrom pathlib import Path\np=argparse.ArgumentParser();p.add_argument('--execute',action='store_true');p.add_argument('--output');p.add_argument('--ready-notice');a=p.parse_args();start=time.monotonic_ns();end=start+20000000000\nnames=['enp21s0','enp23s0','enp25s0']\nPath(a.ready_notice).write_text(json.dumps(dict(status='PASSIVE_SOCKETS_READY',interfaces=names,ready_ns=start,end_ns=end)))\ntime.sleep(.2)\nPath(a.output).write_text(json.dumps(dict(status='PASS_BOUNDED_PASSIVE_OBSERVATION',started_ns=start,ended_ns=end,capped=False,rows=[],socket_statistics={n:dict(packets=0,drops=0) for n in names})))\n")
   b=IdleBackend(native,root/'out',lease.fileno());b.base=root;b.preflight=lambda:None;b.postcheck=lambda:None
   b.empty=lambda:b.receiver is None or b.receiver.child.poll() is not None
   b.inspect=lambda:dict(ifindex=5,prog_id=42,drv_prog_id=42,skb_prog_id=0,hw_prog_id=0)
   if fault=='owner':b.owner=lambda:99
   try:
    if fault:
     with self.assertRaises(ValueError):execute(b)
    else:self.assertEqual(execute(b)['status'],'PASS_IDLE_LIFECYCLE_DIAGNOSTIC_ONLY')
    self.assertTrue(b.observer is None or b.observer.poll() is not None)
    self.assertTrue(b.receiver is None or b.receiver.child.poll() is not None)
    self.assertTrue((root/'out/idle-lifecycle.json').exists())
   finally:b.cancel_observer();b.cancel_native()
 def test_success(self):self.case()
 def test_owner_failure_cleanup(self):self.case('owner')
 def test_generator_forbidden(self):
  with self.assertRaises(ValueError):IdleBackend.generate(None)
if __name__=='__main__':unittest.main()
