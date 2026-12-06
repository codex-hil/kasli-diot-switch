#!/usr/bin/env python3
import json,tempfile,unittest
from pathlib import Path
from afxdp_group_snapshot import snapshot_group
class Snapshot(unittest.TestCase):
 def case(self,fault=None,count=3):
  ports=['enp21s0','enp23s0','enp25s0'][:count];calls=[];clock=[0];checks=[0]
  fixture=json.loads((Path(__file__).resolve().parents[1]/'evidence/afxdp-probe-hardware-2026-10-21/before-ready-window0.json').read_text())
  def attached():
   checks[0]+=1;r={n:True for n in ports}
   if fault=='gone' and checks[0]>3:r[ports[0]]=False
   if fault=='extra':r['enp0s31f6']=True
   return r
  def watch(args,lease,timeout,**kwargs):
   calls.append(args);clock[0]+=1_000_000_000
   r=dict(rc=0,timeout=False,interrupted=False,output='rx_errors: 0\nrx_missed_errors: 0\ntx_errors: 0\n')
   if args[0]=='ethtool':
    if fault=='nic-timeout':r['timeout']=True
    if fault=='nic-missing':r['output']='rx_errors: 0'
    if fault=='late':clock[0]=10_000_000_000
    if fault=='regression':clock[0]=0
   else:
    if fault=='capture':r['rc']=1
    if fault=='telemetry':fixture['sequence_gaps']=1
    Path(args[args.index('--output')+1]).write_text(json.dumps(fixture))
   return r
  with tempfile.TemporaryDirectory() as d:
   if fault=='reuse':(Path(d)/'final-fpga.json').write_text('{}')
   def run():return snapshot_group(watch,0,ports,d,'final',attached,10_000_000_000,now=lambda:clock[0],cancelled=lambda:fault=='cancel')
   if fault:
    with self.assertRaises((ValueError,RuntimeError)):run()
    report=Path(d)/'final-group.json'
    if report.exists():self.assertEqual(json.loads(report.read_text())['status'],'FAIL_GROUP_SNAPSHOT')
   else:
    r=run();self.assertEqual(r['status'],'CAPTURED_GROUP_ATTACHED_NOT_CONSERVATION_SIGNOFF');self.assertEqual(set(r['nic']),set(ports))
    with self.assertRaises(FileExistsError if not (Path(d)/'final-fpga.json').exists() else ValueError):run()
  self.assertLessEqual(sum('capture_panel_counters.py' in str(c) for c in calls),1)
  return calls
 def test_success_duplex_cycle(self):
  for count in (2,3):self.assertEqual(len(self.case(count=count)),count+1)
 def test_failures(self):
  for fault in ('gone','extra','nic-timeout','nic-missing','late','regression','capture','telemetry','reuse','cancel'):
   with self.subTest(fault=fault):self.case(fault)
 def test_topology(self):
  for ports in (['enp21s0'],['enp21s0','enp21s0'],['enp21s0','enp0s31f6']):
   with self.assertRaises(ValueError):snapshot_group(None,0,ports,'/not-used','x',None,1)
if __name__=='__main__':unittest.main(verbosity=2)
