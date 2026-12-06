#!/usr/bin/env python3
import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from ekf_static_review import capture_static
import test_ekf_baseline_admission as fixtures
class Capture(unittest.TestCase):
 def case(self,fault=None):
  inv,nm=fixtures.Baseline().fixture();calls=[]
  with tempfile.TemporaryDirectory() as d:
   def watch(args,lease,timeout):
    calls.append(args);r=dict(rc=0,timeout=False,interrupted=False,output='')
    if 'collect_ekf_isolation_preflight.py' in str(args):
     Path(args[args.index('--output')+1]).write_text(json.dumps(inv))
     if fault=='inventory':r['rc']=1
    elif 'nmcli' in args:
     if 'device' in args:r['output']=nm[args[-1]]['stdout']
     else:r['output']=nm['profiles'][args[-1]]['stdout']
     if fault in ('nm-timeout','nm-interrupt') and 'connection' in args:r['timeout']=fault=='nm-timeout';r['interrupted']=fault=='nm-interrupt'
    else:raise AssertionError(args)
    return r
   def hashes(*args):
    if fault=='hash':raise OSError('Cannot read profile')
    return {'profile':{'sha256':'test-only'}}
   with patch('ekf_profile_integrity.profile_hashes',hashes):
    if fault:
     with self.assertRaises((RuntimeError,OSError)):capture_static(watch,Path('/fake'),Path(d),'before',0)
     self.assertFalse((Path(d)/'before-profile-hashes.json').exists())
    else:
     a,b,c=capture_static(watch,Path('/fake'),Path(d),'before',0);self.assertEqual(a,inv);self.assertEqual(b,nm);self.assertTrue(c)
   self.assertTrue(all('set' not in args and 'modify' not in args and 'up' not in args and 'down' not in args for args in calls))
 def test_success(self):self.case()
 def test_failures(self):
  for f in ('inventory','nm-timeout','nm-interrupt','hash'):
   with self.subTest(fault=f):self.case(f)
if __name__=='__main__':unittest.main(verbosity=2)
