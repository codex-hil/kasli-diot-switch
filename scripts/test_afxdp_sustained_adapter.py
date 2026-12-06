#!/usr/bin/env python3
import copy,json,tempfile,time,unittest
from pathlib import Path
from types import SimpleNamespace
from run_afxdp_cycle import SustainedOps,PAIRS
from afxdp_sustained_plan import PROFILE,sustained_values
from panel_pktgen_calibrate import validate
import test_afxdp_group_executor as lifecycle
from afxdp_group_executor import execute_group
class Sustained(unittest.TestCase):
 def test_commands_budget_and_rejections(self):
  v=sustained_values();calls=[]
  with tempfile.TemporaryDirectory() as d:
   def gen(group,args,*a,**kw):
    calls.append(args);self.assertEqual(a[1],12);Path(args[args.index('--output')+1]).write_text('{}')
    return dict(rc=0,timeout=False,interrupted=False,output='')
   ops=SustainedOps('/fake',d,0,lambda:False,group_watch=gen)
   for src,dst in PAIRS:
    cmd,lease,env=ops.command(src,dst,v);self.assertEqual(cmd[2:7],[dst,'2','35000','800000','1514'])
   group=SimpleNamespace(members={n:{'deadline_ns':time.monotonic_ns()+35_000_000_000} for _,n in PAIRS})
   ops.generate(group,PAIRS,v);self.assertEqual(calls[-1][-2:],['--profile',PROFILE])
   for delta in (1,-1):
    for key in v:
     wrong=dict(v);wrong[key]+=delta
     with self.assertRaises(ValueError):ops.generate(group,PAIRS,wrong)
   short=SimpleNamespace(members={n:{'deadline_ns':time.monotonic_ns()+12_000_000_000} for _,n in PAIRS})
   with self.assertRaises(ValueError):ops.generate(short,PAIRS,v)
   self.assertEqual(len(calls),1)
   with self.assertRaises(ValueError):SustainedOps('/fake',d,0,lambda:False,profile='sanity')
 def test_generator_timeout_still_fatal(self):
  with tempfile.TemporaryDirectory() as d:
   for flag in ('timeout','interrupted','rc'):
    def bad(group,args,*a,**kw):
     Path(args[args.index('--output')+1]).write_text('{}')
     r=dict(rc=0,timeout=False,interrupted=False,output='');r[flag]=1 if flag=='rc' else True;return r
    ops=SustainedOps('/fake',d,0,lambda:False,group_watch=bad)
    group=SimpleNamespace(members={n:{'deadline_ns':time.monotonic_ns()+35_000_000_000} for _,n in PAIRS})
    with self.subTest(flag=flag),self.assertRaises(RuntimeError):ops.generate(group,PAIRS,sustained_values())
 def test_generator_closed_tuple(self):
  validate(*PAIRS[0],**sustained_values(),profile=PROFILE,mode='cycle')
  for profile,mode,src,dst in [(None,'cycle',*PAIRS[0]),(PROFILE,'duplex',*PAIRS[0]),(PROFILE,'cycle','enp0s31f6','enp21s0'),(PROFILE,'cycle',*PAIRS[1])]:
   with self.assertRaises(ValueError):validate(src,dst,**sustained_values(),profile=profile,mode=mode)
  for key in sustained_values():
   v=sustained_values();v[key]+=1
   with self.assertRaises(ValueError):validate(*PAIRS[0],**v,profile=PROFILE,mode='cycle')
 def test_lifecycle_and_failures(self):
  r,e=lifecycle.Lifecycle().case(pairs=PAIRS,profile=PROFILE);self.assertEqual(r['status'],'PASS_GROUP_RX_TRIAL')
  self.assertTrue(all(v['test_unique']==800000 for v in r['reviews'].values()))
  for fault in ('preflight','launch','ownership','not-ready','receiver-death','baseline','generator','final','ack','sequence','overflow','pcs','policy','pktgen','cancel','foreign','detach-fail'):
   with self.subTest(fault=fault):
    r,e=lifecycle.Lifecycle().case(fault,pairs=PAIRS,profile=PROFILE);self.assertNotEqual(r['status'],'PASS_GROUP_RX_TRIAL')
    if fault in ('baseline','generator','final'):self.assertFalse(any(k=='ack' for k,_ in e))
  with self.assertRaises(ValueError):execute_group(None,None,PAIRS[:2],PROFILE)
if __name__=='__main__':unittest.main(verbosity=2)
