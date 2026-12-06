#!/usr/bin/env python3
"""Exercise only the termination function, without importing/running HDL tools."""
import ast,os,signal,subprocess,sys,unittest
from pathlib import Path
class Termination(unittest.TestCase):
 def handler(self,child):
  tree=ast.parse(Path(__file__).with_name('sim_ghdl.py').read_text())
  function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='terminate_owned')
  ns=dict(os=os,signal=signal,active_child=[child]);exec(compile(ast.Module(body=[function],type_ignores=[]),'termination-only','exec'),ns);return ns['terminate_owned']
 def test_owned_group_stopped(self):
  child=subprocess.Popen([sys.executable,'-c','import time;time.sleep(30)'],start_new_session=True)
  try:
   with self.assertRaises(SystemExit) as e:self.handler(child)(signal.SIGTERM,None)
   self.assertEqual(e.exception.code,143);self.assertEqual(child.wait(timeout=2),-signal.SIGTERM)
  finally:
   if child.poll() is None:os.killpg(child.pid,signal.SIGKILL);child.wait()
 def test_parallel_owned_cleanup(self):
  tree=ast.parse(Path(__file__).with_name('run_ingress_cached_compare.py').read_text())
  function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='stop_owned')
  children=[subprocess.Popen([sys.executable,'-c','import time;time.sleep(30)'],start_new_session=True) for _ in range(2)]
  ns=dict(os=os,signal=signal,subprocess=subprocess,children=children)
  exec(compile(ast.Module(body=[function],type_ignores=[]),'parallel-cleanup-only','exec'),ns)
  try:
   ns['stop_owned']();self.assertEqual([p.returncode for p in children],[-signal.SIGTERM]*2)
  finally:
   for child in children:
    if child.poll() is None:os.killpg(child.pid,signal.SIGKILL);child.wait()
 def test_setup_owned_return_and_failure(self):
  tree=ast.parse(Path(__file__).with_name('run_ingress_cached_compare.py').read_text())
  functions=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('stop_owned','run_owned')]
  ns=dict(os=os,signal=signal,subprocess=subprocess,children=[])
  exec(compile(ast.Module(body=functions,type_ignores=[]),'setup-cleanup-only','exec'),ns)
  self.assertEqual(ns['run_owned']([sys.executable,'-c','raise SystemExit(1)']).returncode,1)
  with self.assertRaises(subprocess.CalledProcessError):ns['run_owned']([sys.executable,'-c','raise SystemExit(2)'],check=True)
  self.assertTrue(all(c.poll() is not None for c in ns['children']))
 def test_none_or_completed(self):
  with self.assertRaises(SystemExit):self.handler(None)(signal.SIGTERM,None)
  child=subprocess.Popen([sys.executable,'-c','pass']);child.wait()
  with self.assertRaises(SystemExit):self.handler(child)(signal.SIGTERM,None)
if __name__=='__main__':unittest.main(verbosity=2)
