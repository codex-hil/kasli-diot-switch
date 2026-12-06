"""Station argv/absolute budgets using mocked commands, no hardware calls."""
import json,tempfile,unittest
from pathlib import Path
from kd09_contention_station import StationIO
from kd09_contention_observation import NICS
class Collector:
 def __init__(self,d):self.base=Path(d);self.directory=Path(d);self.lease=0;self.time=1000000000;self.fault=None
 def check_lease(self):pass
 def bounded(self,argv,lease,timeout):
  self.time+=50000000
  if '--inspect' in argv:
   n=argv[-1];owner=42 if n=='enp21s0' else 0
   if self.fault=='owner' and n=='enp23s0':owner=99
   out=json.dumps(dict(ifindex=NICS[n],prog_id=owner,drv_prog_id=owner,skb_prog_id=0,hw_prog_id=0))
  elif argv[0]=='ethtool':out='rx_errors: 0\nrx_missed_errors: 0\ntx_errors: 0\n'
  else:
   self.time+=4000000000 if self.fault=='late' else 2900000000
   Path(argv[-1]).write_text('{}');out=''
  return dict(rc=0,timeout=False,interrupted=False,output=out)
class Capture(unittest.TestCase):
 def test_bounded_capture(self):
  with tempfile.TemporaryDirectory() as d:
   c=Collector(d);io=StationIO(c,'/synthetic/probe');io.now=lambda:c.time
   r=io.capture_contention('pressure',c.time+3900000000,42)
   self.assertLessEqual(r['ended_ns'],r['deadline_ns']);self.assertEqual(set(r['nic']),set(NICS))
 def test_early_previous_phase_does_not_extend_capture(self):
  with tempfile.TemporaryDirectory() as d:
   c=Collector(d);io=StationIO(c,'/synthetic/probe');io.now=lambda:c.time
   start=c.time;r=io.capture_contention('recovery',start+5000000000,42)
   self.assertEqual(r['deadline_ns'],start+3900000000)
 def test_foreign_and_late_rejected(self):
  for fault in ('owner','late'):
   with tempfile.TemporaryDirectory() as d:
    c=Collector(d);c.fault=fault;io=StationIO(c,'/synthetic/probe');io.now=lambda:c.time
    with self.assertRaises((ValueError,RuntimeError,TimeoutError)):io.capture_contention('pressure',c.time+3900000000,42)
if __name__=='__main__':unittest.main()
