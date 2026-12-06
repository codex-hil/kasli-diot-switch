import unittest
from kd09_idle_lifecycle import execute
from afxdp_fanin_executor import CleanupUnknown
class Backend:
 def __init__(self,fault=None):self.time=1_000_000_000;self.fault=fault;self.calls=[]
 def now(self):return self.time
 def preflight(self):self.calls.append('preflight')
 def start_observer(self):return dict(status='bad' if self.fault=='readiness' else 'PASSIVE_SOCKETS_READY',ready_ns=1,end_ns=20_000_000_000)
 def start_idle_native(self):
  self.calls.append('attach')
  if self.fault=='partial':raise RuntimeError('partial start')
  return dict(owned=42,deadline_ns=self.time+1_000_000_000)
 def owner(self):return 99 if self.fault=='foreign' else 42
 def wait_finished(self):self.time+=1_000_000_000
 def ack(self,owner):self.calls.append('ack')
 def native_result(self):return dict(status='PASS_RX_PROBE',cleanup_ok=True,zero_copy=True,statistics_valid=True,malformed=0,rx_dropped=0,rx_invalid_descs=0,rx_ring_full=1 if self.fault=='kernel' else 0,packets=0,bytes=0)
 def native_empty(self):return self.fault!='residual'
 def finish_observer(self):
  self.time=20_000_000_000
  return dict(status='PASS_BOUNDED_PASSIVE_OBSERVATION',started_ns=0,ended_ns=self.time,capped=False,rows=[],socket_statistics={n:dict(packets=0,drops=0) for n in ('enp21s0','enp23s0','enp25s0')})
 def postcheck(self):pass
 def cancel_native(self):self.calls.append('cancelnative');return self.fault!='residual'
 def cancel_observer(self):self.calls.append('cancelobserver');return self.fault!='observer'
 def save(self,r):self.receipt=r
class Lifecycle(unittest.TestCase):
 def test_success(self):self.assertEqual(execute(Backend())['status'],'PASS_IDLE_LIFECYCLE_DIAGNOSTIC_ONLY')
 def test_failures(self):
  for f in ('readiness','partial','foreign','kernel','residual','observer'):
   b=Backend(f)
   with self.subTest(fault=f),self.assertRaises((ValueError,RuntimeError)):execute(b)
   if f in ('residual','observer'):self.assertEqual(b.receipt['status'],'CLEANUP_UNKNOWN_RETAIN_LEASES')
   if f=='readiness':self.assertNotIn('attach',b.calls)
if __name__=='__main__':unittest.main()
