#!/usr/bin/env python3
import copy,json,unittest
from unittest.mock import patch
from pathlib import Path
from ekf_quiesce_io import QuiesceIO,NICS
class IO(unittest.TestCase):
 def setUp(self):self.actions=json.loads((Path(__file__).resolve().parents[1]/'evidence/ekf-runtime-quiesce-plan.json').read_text())['actions']
 def fake(self,fault=None):
  state={};calls=[]
  def run(args):
   calls.append(args)
   if args[:2]==['ip','-j']:
    n=args[-1];mac,pci=NICS[n]
    return json.dumps([dict(ifname=n,address='bad' if fault=='identity' else mac,parentdev=pci,link_type='ether',flags=['UP'])])
   if args[:2]==['nmcli','-g']:return state.get(args[2],'yes')
   if args[:2]==['sysctl','-n']:return state.get(args[-1],'0')
   if args[:2]==['sysctl','-w']:
    k,v=args[-1].split('=');state[k]=v
   elif args[0]=='nmcli':state['GENERAL.AUTOCONNECT' if args[-2]=='autoconnect' else 'GENERAL.NM-MANAGED']=args[-1]
   if fault=='timeout':raise TimeoutError('timed out after effect')
   if fault=='mismatch':state.clear()
   return ''
  return QuiesceIO(run),calls,state
 def test_all_actions_and_undo(self):
  io,calls,state=self.fake()
  for a in self.actions:io.execute(a);io.execute(a,undo=True)
  self.assertTrue(calls)
 def test_modified_actions_reject_before_run(self):
  for change in [dict(device='enp0s31f6'),dict(kind='shell'),dict(apply=['rm','-rf','/']),dict(undo=['nmcli','networking','off'])]:
   a=copy.deepcopy(self.actions[0]);a.update(change);io,calls,_=self.fake()
   with self.assertRaises(ValueError):io.execute(a)
   self.assertEqual(calls,[])
 def test_sysctl_escape_rejected(self):
  a=copy.deepcopy(self.actions[2]);a['path']='/proc/sys/net/ipv6/conf/all/disable_ipv6';io,calls,_=self.fake()
  with self.assertRaises(ValueError):io.execute(a)
  self.assertEqual(calls,[])
 def test_identity_prevents_write(self):
  io,calls,_=self.fake('identity')
  with self.assertRaises(RuntimeError):io.execute(self.actions[0])
  self.assertEqual(len(calls),1)
 def test_ambiguous_timeout_readback(self):
  io,calls,state=self.fake('timeout')
  with self.assertRaisesRegex(RuntimeError,'readback=True'):io.execute(self.actions[0])
  self.assertEqual(state['GENERAL.AUTOCONNECT'],'no');self.assertEqual(calls[-1][:2],['nmcli','-g'])
 def test_readback_mismatch(self):
  io,_,_=self.fake('mismatch')
  with self.assertRaisesRegex(RuntimeError,'readback mismatch'):io.execute(self.actions[0])
 def test_live_requires_exact_lease(self):
  with patch('ekf_quiesce_io.os.geteuid',return_value=0),patch('ekf_quiesce_io.os.readlink',return_value='/tmp/other.lock'):
   with self.assertRaises(ValueError):QuiesceIO(live=True,lock_fd=0)
 def test_live_command_timeout_bound(self):
  io,_,_=self.fake()
  with patch.object(io,'_lease'),patch('ekf_quiesce_io.subprocess.run') as run:
   run.return_value.returncode=0;run.return_value.stdout='ok'
   self.assertEqual(io._system(['ip','-j','link','show','dev','enp21s0']),'ok')
   self.assertEqual(run.call_args.kwargs['timeout'],6)
 def test_no_implicit_live_backend(self):
  with self.assertRaises(ValueError):QuiesceIO()
if __name__=='__main__':unittest.main(verbosity=2)
