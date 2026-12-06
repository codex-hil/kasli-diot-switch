#!/usr/bin/env python3
"""Check the mixed-test runner's own cleanup without invoking HDL tools."""
import ast,os,signal,subprocess,sys,types,unittest
from pathlib import Path
class Cleanup(unittest.TestCase):
 def namespace(self,process_module=subprocess):
  tree=ast.parse(Path(__file__).with_name('run_ingress_background.py').read_text())
  f=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='run_owned')
  ns=dict(os=os,signal=signal,subprocess=process_module,active=[])
  exec(compile(ast.Module(body=[f],type_ignores=[]),'owned-background','exec'),ns)
  return ns
 def test_return_codes_and_empty_ownership(self):
  ns=self.namespace()
  for code in (0,2):
   p=ns['run_owned']([sys.executable,'-c',f'raise SystemExit({code})'])
   self.assertEqual(p.returncode,code);self.assertEqual(ns['active'],[])
 def test_interrupted_wait_stops_own_child(self):
  created=[]
  def start(*args,**kwargs):
   p=subprocess.Popen(*args,**kwargs);created.append(p);original=p.wait;calls=[0]
   def wait(*a,**kw):
    calls[0]+=1
    if calls[0]==1:raise SystemExit(143)
    return original(*a,**kw)
   p.wait=wait
   return p
  ns=self.namespace(types.SimpleNamespace(Popen=start,TimeoutExpired=subprocess.TimeoutExpired))
  try:
   with self.assertRaises(SystemExit):ns['run_owned']([sys.executable,'-c','import time;time.sleep(30)'])
   self.assertEqual(ns['active'],[]);self.assertEqual(created[0].returncode,-signal.SIGTERM)
  finally:
   for p in created:
    if p.poll() is None:os.killpg(p.pid,signal.SIGKILL);p.wait()
if __name__=='__main__':unittest.main(verbosity=2)
