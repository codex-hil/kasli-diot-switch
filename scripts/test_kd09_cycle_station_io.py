import json,shutil,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from kd09_cycle_station_io import StationIO
from plan_ekf_quiesce import NICS
ROOT=Path(__file__).resolve().parents[1]
class IO(unittest.TestCase):
 def case(self,fault=None):
  with tempfile.TemporaryDirectory() as t:
   calls=[];ticks=[0];owners={n:41+i for i,n in enumerate(NICS)}
   def lease():
    calls.append('lease')
    if fault=='lease':raise ValueError('Missing canonical lease')
   def bounded(argv,fd,timeout):
    calls.append(argv);ticks[0]+=800000000 if fault=='budget' else 10000000
    if '--inspect' in argv:
     n=argv[-1];owner=99 if fault=='foreign' else owners[n];return dict(rc=0,timeout=False,interrupted=False,output=json.dumps(dict(ifindex=5+list(NICS).index(n),prog_id=owner,drv_prog_id=owner,skb_prog_id=0,hw_prog_id=0)))
    if 'ethtool'==argv[0]:return dict(rc=0,timeout=False,interrupted=False,output='rx_errors: 0\nrx_missed_errors: 0\ntx_errors: 0\nrx_packets: 800000\n')
    shutil.copy2(ROOT/'evidence/kd09-long-hardware-v1-2026-10-27/results/final-ready-window0.json',argv[-1]);return dict(rc=0,timeout=False,interrupted=False,output='')
   c=SimpleNamespace(base=ROOT/'scripts',lease=0,directory=Path(t),check_lease=lease,bounded=bounded)
   io=StationIO(c,'/unused-probe');io.now=lambda:ticks[0]
   if fault:
    with self.assertRaises((ValueError,RuntimeError,TimeoutError)):io.capture('final',6000000000,owners)
   else:
    r=io.capture('final',6000000000,owners);self.assertEqual(set(r['nic']),set(NICS));self.assertLess(r['ended_ns']-r['started_ns'],6000000000);self.assertEqual(len(bytes.fromhex(r['raw_hex'])),1371)
   return calls
 def test_shared_capture(self):self.case()
 def test_lease_foreign_and_total_budget(self):
  for f in ('lease','foreign','budget'):
   with self.subTest(f=f):self.case(f)
if __name__=='__main__':unittest.main()
