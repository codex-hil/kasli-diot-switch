#!/usr/bin/env python3
import copy,json,tempfile,unittest
from pathlib import Path
from afxdp_group_barrier import Barrier
from afxdp_group_snapshot import acquire_phase,validate_group_fpga,GroupLinkNotReady
PAIRS=[('enp21s0','enp23s0'),('enp23s0','enp21s0')]
class Readiness(unittest.TestCase):
 def case(self,masks,*,bad=False,short=False,phase='baseline'):
  clock=[0];calls=[];fixture=json.loads((Path(__file__).resolve().parents[1]/'evidence/afxdp-probe-hardware-2026-10-21/before-ready-window0.json').read_text());b=Barrier(PAIRS)
  for _,n in PAIRS:b.receiver_ready(n,9_000_000_000 if short else 15_000_000_000,0)
  if phase=='final':
   b.baseline_complete(0,True,True);b.generator_complete(0,True)
   for _,n in PAIRS:b.receiver_finished(n,15_000_000_000)
   clock[0]=15_000_000_000
  def watch(args,lease,timeout,**kw):
   if args[0]=='ethtool':calls.append('nic');clock[0]+=100_000_000;return dict(rc=0,timeout=False,interrupted=False,output='rx_errors: 0\nrx_missed_errors: 0\ntx_errors: 0\n')
   index=calls.count('fpga');calls.append('fpga');clock[0]+=3_000_000_000;j=copy.deepcopy(fixture)
   for p in j['packets']:p['link_mask']=masks[min(index,len(masks)-1)];p['error']=1 if bad else 0
   Path(args[args.index('--output')+1]).write_text(json.dumps(j));return dict(rc=0,timeout=False,interrupted=False,output='')
  with tempfile.TemporaryDirectory() as d:
   expected=not bad and not short and 7 in masks[:3] and (phase=='baseline' or masks[0]==7)
   def run():return acquire_phase(b,watch,0,d,phase,lambda:{n:True for _,n in PAIRS},now=lambda:clock[0])
   if expected:
    report=run();self.assertEqual(b.state,'GENERATING' if phase=='baseline' else 'ACK');self.assertEqual(len(report['readiness_windows']),masks.index(7)+1)
   else:
    with self.assertRaises((ValueError,RuntimeError)):run()
    self.assertEqual(b.state,'ABORT')
   files=list(Path(d).glob('*-fpga.json'));self.assertEqual(len(files),calls.count('fpga'))
   self.assertEqual(b.acks,set());return calls
 def test_ready_second_third(self):
  self.assertEqual(self.case([2,7]),['fpga','fpga','nic','nic']);self.assertEqual(self.case([2,2,7]),['fpga','fpga','fpga','nic','nic'])
 def test_bounds_and_invalid(self):
  self.assertEqual(self.case([2,2,2,7]),['fpga']*3)
  self.assertEqual(self.case([2,7],short=True),['fpga'])
  self.assertEqual(self.case([2,7],bad=True),['fpga'])
  self.assertEqual(self.case([2,7],phase='final'),['fpga'])
 def test_original_failure_classified_without_mutation(self):
  p=Path(__file__).resolve().parents[1]/'evidence/afxdp-duplex-v1-hardware-2026-10-22/duplex/baseline-fpga.json';j=json.loads(p.read_text());before=copy.deepcopy(j)
  with self.assertRaises(GroupLinkNotReady):validate_group_fpga(j)
  self.assertEqual(j,before)
  for fault in ('error','schema','gap','mask'):
   v=copy.deepcopy(j)
   if fault=='error':v['packets'][0]['error']=1
   if fault=='schema':del v['packets'][0]['banks'][0]['counters']['checked_eof']
   if fault=='gap':v['sequence_gaps']=1
   if fault=='mask':v['packets'][0]['link_mask']=8
   with self.subTest(fault=fault),self.assertRaises(ValueError):validate_group_fpga(v)
if __name__=='__main__':unittest.main(verbosity=2)
