#!/usr/bin/env python3
import json,tempfile,unittest,time
from types import SimpleNamespace
from pathlib import Path
from run_afxdp_cycle import CycleOps,PAIRS,BANKS
from panel_pktgen_calibrate import pairs_for
import test_ekf_static_review as fixtures
class Cycle(unittest.TestCase):
 def test_command_topology_and_preflight(self):
  values=dict(count=1000,size=60,pps=1000);v=fixtures.Static().fixture();calls=[]
  with tempfile.TemporaryDirectory() as d:
   def watch(args,*a,**kw):
    calls.append(args)
    if '--inspect' in args:return dict(rc=0,timeout=False,interrupted=False,output=json.dumps(dict(ifindex=5,prog_id=0,drv_prog_id=0,skb_prog_id=0,hw_prog_id=0)))
    Path(args[args.index('--output')+1]).write_text(json.dumps(dict(status='PASS_FRESH_READY_WINDOW')));return dict(rc=0,timeout=False,interrupted=False,output='')
   def gen(group,args,*a,**kw):
    calls.append(args);self.assertEqual(a[1],3);Path(args[args.index('--output')+1]).write_text('{}');return dict(rc=0,timeout=False,interrupted=False,output='')
   ops=CycleOps('/fake',d,0,lambda:False,watch_fn=watch,group_watch=gen,static_capture=lambda *a:(v[0],v[2],v[4]));ops.pktgen_absent=lambda:True
   result=ops.preflight(PAIRS,values);self.assertEqual(result['bank_map'],BANKS);self.assertEqual(set(result['xdp']),set(BANKS))
   for src,dst in PAIRS:
    cmd,_,_=ops.command(src,dst,values);self.assertEqual(cmd[2],dst);self.assertEqual(cmd[4],'20000')
   ops.generate(SimpleNamespace(members={n:{'deadline_ns':time.monotonic_ns()+15_000_000_000} for n in ops.banks}),PAIRS,values);cmd=calls[-1];self.assertEqual(cmd[cmd.index('--mode')+1],'cycle');self.assertEqual(pairs_for('cycle',PAIRS[0][0],PAIRS[0][1]),list(PAIRS))
   with self.assertRaises(ValueError):ops.preflight(PAIRS[:2],values)
   with self.assertRaises(ValueError):ops.command('enp0s31f6','enp21s0',values)
   with self.assertRaises(ValueError):CycleOps('/fake',d,0,lambda:False,profile='min-100k')
 def test_load_profiles_and_rejections(self):
  from afxdp_load_profiles import profile_values
  for name,size in [(prefix+'-'+str(count//1000)+'k',size) for count in (10000,50000,80000) for prefix,size in [('min',60),('mid',512),('max',1514)]]:
   count=int(name.split('-')[1][:-1])*1000
   with tempfile.TemporaryDirectory() as d:
    calls=[]
    def gen(group,args,*a,**kw):
     calls.append(args);self.assertEqual(a[1],3)
     Path(args[args.index('--output')+1]).write_text('{}')
     return dict(rc=0,timeout=False,interrupted=False,output='')
    ops=CycleOps('/fake',d,0,lambda:False,profile=name,group_watch=gen)
    values=profile_values(name);self.assertEqual(values,dict(count=count,size=size,pps=count))
    group=SimpleNamespace(members={n:{'deadline_ns':time.monotonic_ns()+15_000_000_000} for n in BANKS})
    ops.generate(group,PAIRS,values)
    cmd=calls[-1]
    for key,v in [('--count',count),('--size',size),('--pps',count)]:self.assertEqual(cmd[cmd.index(key)+1],str(v))
    with self.assertRaises(ValueError):ops.generate(group,PAIRS,dict(values,count=count+1))
    with self.assertRaises(ValueError):ops.command(*PAIRS[0],dict(values,pps=count+1))
  for profile in ['min-100k','max-100k','unknown']:
   with self.assertRaises(ValueError):CycleOps('/fake','/tmp',0,lambda:False,profile=profile)
if __name__=='__main__':unittest.main(verbosity=2)
