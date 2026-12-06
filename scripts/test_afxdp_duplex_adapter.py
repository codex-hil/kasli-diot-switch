#!/usr/bin/env python3
import json,tempfile,unittest,time
from types import SimpleNamespace
from pathlib import Path
from run_afxdp_duplex import LiveOps,PAIRS,DUPLEX_PROFILES,duplex_values
import test_ekf_static_review as fixtures
class Adapter(unittest.TestCase):
 def case(self,fault=None,profile='sanity'):
  calls=[];v=fixtures.Static().fixture()
  with tempfile.TemporaryDirectory() as d:
   def capture(*args):
    if fault=='static-read':raise OSError('Read failed')
    if args[3]=='policy-before':return v[0],v[2],v[4]
    return v[1],v[3],dict(v[5],extra='changed') if fault=='policy-change' else v[5]
   def watch(args,lease,timeout,**kwargs):
    calls.append(args);r=dict(rc=0,timeout=False,interrupted=False,output='')
    if '--inspect' in args:
     r['output']=json.dumps(dict(ifindex=5,prog_id=0,drv_prog_id=0,skb_prog_id=0,hw_prog_id=0))
     if fault=='inspect-schema':r['output']='{}'
    elif '--cleanup' in args:
     if fault=='detach':r['rc']=1
    elif any('wait_panel_ready.py' in x for x in args):
     Path(args[args.index('--output')+1]).write_text(json.dumps(dict(status='FAIL' if fault=='pcs' else 'PASS_FRESH_READY_WINDOW')))
    else:raise AssertionError(args)
    return r
   def groupwatch(group,args,lease,timeout,**kwargs):
    self.assertEqual(timeout,2);calls.append(args)
    if fault=='generator-timeout':return dict(rc=-15,timeout=True,interrupted=False,output='')
    if fault=='generator-cancel':return dict(rc=0,timeout=False,interrupted=True,output='')
    Path(args[args.index('--output')+1]).write_text(json.dumps({'fake':'generator'}));return dict(rc=0,timeout=False,interrupted=False,output='')
   ops=LiveOps('/fake-probe',d,0,lambda:False,watch_fn=watch,group_watch=groupwatch,static_capture=capture,profile=profile);ops.pktgen_absent=lambda:fault!='existing-pktgen'
   values=duplex_values(profile)
   if fault in ('static-read','inspect-schema','pcs','existing-pktgen'):
    with self.assertRaises((RuntimeError,ValueError,OSError)):ops.preflight(PAIRS,values)
   else:
    before=ops.preflight(PAIRS,values);self.assertEqual(before['bank_map'],{'enp23s0':2,'enp21s0':0})
    command,lease,env=ops.command(*PAIRS[0],values);self.assertEqual(command[:5],['/fake-probe','--execute','enp21s0','2','15000']);self.assertEqual(command[5:7],[str(values['count']),str(values['size'])])
    if fault in ('generator-timeout','generator-cancel'):
     with self.assertRaises(RuntimeError):ops.generate(SimpleNamespace(members={n:{'deadline_ns':time.monotonic_ns()+15_000_000_000} for n in ops.banks}),PAIRS,values)
    else:
     self.assertEqual(ops.generate(SimpleNamespace(members={n:{'deadline_ns':time.monotonic_ns()+15_000_000_000} for n in ops.banks}),PAIRS,values),{'fake':'generator'})
     generated=next(c for c in calls if any('panel_pktgen_calibrate.py' in x for x in c))
     for key in ('count','size','pps'):self.assertEqual(generated[generated.index('--'+key)+1],str(values[key]))
     wrong=dict(values,count=values['count']+1)
     with self.assertRaises(ValueError):ops.preflight(PAIRS,wrong)
     with self.assertRaises(ValueError):ops.command(*PAIRS[0],wrong)
    if fault=='detach':
     with self.assertRaises(RuntimeError):ops.detach('enp21s0',123)
    else:ops.detach('enp21s0',123)
    self.assertEqual(ops.final_policy(before),fault!='policy-change');self.assertTrue(ops.final_ready());self.assertTrue((Path(d)/'pcs-ready-1.json').exists());self.assertTrue((Path(d)/'pcs-ready-2.json').exists())
   self.assertFalse(any('nmcli' in c and any(x in c for x in ('set','modify','up','down')) for c in calls))
   with self.assertRaises(ValueError):ops.command('enp0s31f6','enp21s0',values)
 def test_success(self):
  for profile in DUPLEX_PROFILES:
   with self.subTest(profile=profile):self.case(profile=profile)
  for name in ('min-100k','wire-rate','unknown'):
   with self.assertRaises(ValueError):duplex_values(name)
 def test_failures(self):
  for fault in ('static-read','inspect-schema','pcs','existing-pktgen','generator-timeout','generator-cancel','detach','policy-change'):
   with self.subTest(fault=fault):self.case(fault)
if __name__=='__main__':unittest.main(verbosity=2)
