#!/usr/bin/env python3
import os,sys,time,unittest
from afxdp_rx_processes import Receivers,watch_group_command
from afxdp_group_barrier import Barrier
PREFIX="import os,time; print('OWNERSHIP_CANDIDATE 123 5',flush=True); print('RX_DEADLINE_NS '+str(time.monotonic_ns()+15000000000),flush=True); print('READY_ZERO_COPY',flush=True); print('RX_FINISHED_ATTACHED',flush=True); "
class Processes(unittest.TestCase):
 def pump_until(self,g,predicate):
  end=time.monotonic()+3
  while not predicate() and time.monotonic()<end:g.pump(.02)
  self.assertTrue(predicate())
 def test_two_and_three_private_ack(self):
  for names in (['enp21s0','enp23s0'],['enp21s0','enp23s0','enp25s0']):
   g=Receivers();fd=os.open('/dev/null',os.O_RDONLY)
   try:
    for n in names:g.start(n,[sys.executable,'-c',PREFIX+"assert os.read(int(os.environ['KASLI_AFXDP_TEARDOWN_FD']),1)==b'A'; print('ACK_OK',flush=True)"],fd)
    self.pump_until(g,lambda:all(m['finished'] for m in g.members.values()))
    pairs=[(names[i],names[(i+1)%len(names)]) for i in range(len(names))];b=Barrier(pairs)
    now=time.monotonic_ns()
    for n in names:b.receiver_ready(n,now+15000000000,now)
    b.baseline_complete(now,True,True);b.generator_complete(now,True)
    for n in names:b.receiver_finished(n,now)
    with self.assertRaises(ValueError):g.ack_all(b)
    b.final_complete(now,True,True);g.ack_all(b)
    self.pump_until(g,lambda:all(m['process'].poll() is not None for m in g.members.values()))
    g.close();self.assertTrue(all(m['acked'] for m in g.members.values()));self.assertTrue(all(m['process'].returncode==0 for m in g.members.values()))
   finally:g.close();os.close(fd)
 def test_marker_error_and_owned_cleanup(self):
  for code in ("print('READY_ZERO_COPY',flush=True);import time;time.sleep(10)",PREFIX+"print('RX_FINISHED_ATTACHED',flush=True);time.sleep(10)"):
   g=Receivers();fd=os.open('/dev/null',os.O_RDONLY)
   try:
    g.start('enp21s0',[sys.executable,'-c',code],fd)
    with self.assertRaises(ValueError):self.pump_until(g,lambda:False)
   finally:g.close(.1);os.close(fd)
   self.assertIsNotNone(g.evidence()['enp21s0']['rc'])
 def test_kill_escalation(self):
  g=Receivers();fd=os.open('/dev/null',os.O_RDONLY)
  try:
   code="import signal;signal.signal(signal.SIGTERM,signal.SIG_IGN);"+PREFIX+"time.sleep(10)"
   g.start('enp21s0',[sys.executable,'-c',code],fd)
   self.pump_until(g,lambda:g.members['enp21s0']['ready'])
   g.close(.05);self.assertEqual(g.members['enp21s0']['process'].returncode,-9);self.assertEqual(g.evidence()['enp21s0']['owned']['program_id'],123)
  finally:g.close();os.close(fd)
 def test_group_command_monitor(self):
  for fault in (None,'cancel','receiver-death'):
   g=Receivers();fd=os.open('/dev/null',os.O_RDONLY)
   try:
    g.start('enp21s0',[sys.executable,'-c',PREFIX+("time.sleep(.05)" if fault=='receiver-death' else "time.sleep(10)")],fd)
    self.pump_until(g,lambda:g.members['enp21s0']['ready'])
    r=watch_group_command(g,[sys.executable,'-c',"import time;time.sleep(.2);print('GENERATOR_DONE')"],fd,1,cancelled=lambda:fault=='cancel',grace=.1)
    if fault:self.assertTrue(r['interrupted']);self.assertIsNotNone(r['group_stop_reason'])
    else:self.assertEqual(r['rc'],0);self.assertIsNone(r['group_stop_reason'])
    if fault=='cancel':self.assertFalse(r['command_started'])
   finally:g.close(.1);os.close(fd)
 def test_dead_receiver_and_launch_failure(self):
  g=Receivers();fd=os.open('/dev/null',os.O_RDONLY)
  try:
   g.start('enp21s0',[sys.executable,'-c',PREFIX+'raise SystemExit(3)'],fd)
   with self.assertRaises(FileNotFoundError):g.start('enp23s0',['/does-not-exist'],fd)
   self.pump_until(g,lambda:g.members['enp21s0']['process'].poll() is not None)
   self.assertFalse(g.attached()['enp21s0'])
  finally:g.close();os.close(fd)
if __name__=='__main__':unittest.main(verbosity=2)
