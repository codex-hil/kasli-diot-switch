import json,os,sys,tempfile,time,unittest
from kd09_cycle_transport import Transport
SCRIPT='''import os,json,sys,time
owner=int(sys.argv[1]);idx=int(sys.argv[2]);deadline=time.monotonic_ns()
print('OWNERSHIP_CANDIDATE',owner,idx,flush=True)
print('RX_DEADLINE_NS',deadline,flush=True)
print('READY_ZERO_COPY',flush=True)
print('RX_FINISHED_ATTACHED',flush=True)
if os.read(int(os.environ['KASLI_AFXDP_TEARDOWN_FD']),1)!=b'A':sys.exit(3)
print(json.dumps(dict(sequence_status='PASS_SEQUENCES',expected=800000,unique=800000,missing=0,duplicates=0,reordered=0,invalid_sequence=0,foreign=0,wrong_source=0,malformed_frames=0)),flush=True)
print(json.dumps(dict(status='PASS_RX_PROBE',stage='pre_detach_snapshot',zero_copy=True,statistics_valid=True,cleanup_ok=True,packets=800000,bytes=800000*1514,malformed=0,rx_dropped=0,rx_invalid_descs=0,rx_ring_full=0)),flush=True)
'''
class Pipes(unittest.TestCase):
 def test_three_real_children_private_ack(self):
  t=Transport()
  with tempfile.TemporaryFile() as lease:
   try:
    for i,n in enumerate(('enp21s0','enp23s0','enp25s0')):t.start(n,[sys.executable,'-c',SCRIPT,str(41+i),str(5+i)],lease.fileno(),5+i,time.monotonic_ns()+2000000000)
    for n in t.children:t.finished(n)
    for i,n in enumerate(t.children):
     t.ack(n,41+i,time.monotonic_ns());self.assertEqual(t.result(n,time.monotonic_ns()+2000000000)['unique'],800000)
   finally:
    for n in reversed(t.attempted):self.assertTrue(t.cancel_attempt(n))
 def test_bad_second_identity_cleanup_all_owned(self):
  t=Transport()
  with tempfile.TemporaryFile() as lease:
   try:
    t.start('enp21s0',[sys.executable,'-c',SCRIPT,'41','5'],lease.fileno(),5,time.monotonic_ns()+2000000000)
    with self.assertRaises(ValueError):t.start('enp23s0',[sys.executable,'-c',SCRIPT,'42','99'],lease.fileno(),6,time.monotonic_ns()+2000000000)
   finally:
    for n in reversed(t.attempted):self.assertTrue(t.cancel_attempt(n))
   self.assertTrue(all(c.child.poll() is not None for c in t.children.values()))
   with self.assertRaises(ValueError):t.cancel_attempt('enp0s31f6')
if __name__=='__main__':unittest.main()
