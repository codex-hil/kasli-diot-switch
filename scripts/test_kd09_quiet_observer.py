import copy,json,tempfile,unittest
from pathlib import Path
from functools import reduce
from operator import xor
from types import SimpleNamespace
from kd09_test_model import capture
from afxdp_fanin_live import raw_window
from kd09_quiet_observer import quiet_interval,QuietObserver
class Quiet(unittest.TestCase):
 def setUp(self):self.a=raw_window(capture(0,1,0),9)[-1];self.b=raw_window(capture(2,3,0),9)[-1]
 def test_quiet(self):self.assertEqual(quiet_interval(self.a,self.b)['rx_delta'],[0,0,0])
 def test_negative(self):
  for at,n in ((34,1),(250,1),(418,1),(450,1),(458,1),(466,1)):
   b=bytearray(self.b);b[at:at+8]=(int.from_bytes(b[at:at+8],'little')+n).to_bytes(8,'little');b[-1]=reduce(xor,b[:-1],0)
   with self.subTest(offset=at),self.assertRaises(ValueError):quiet_interval(self.a,bytes(b))
 def test_stale(self):
  with self.assertRaises(ValueError):quiet_interval(self.a,self.a)
 def test_full_callback(self):
  with tempfile.TemporaryDirectory() as tmp:
   calls=[];c=SimpleNamespace(directory=Path(tmp),base=Path('offline'),lease=0)
   def run(cmd):
    if cmd[0]=='ip':return '[{"addr_info":[]}]'
    return '1' if cmd[0]=='sysctl' else 'no'
   c.run=run
   def bounded(cmd,lease,timeout):
    calls.append((cmd,timeout));path=Path(cmd[-1])
    if 'capture_panel_counters.py' in str(cmd[1]):path.write_text(json.dumps(capture(len(calls)*2,len(calls)*2,0)))
    else:path.write_text(json.dumps(dict(status='PASS_BOUNDED_PASSIVE_OBSERVATION',started_ns=0,ended_ns=20_000_000_000,capped=False,rows=[],socket_statistics={n:dict(packets=0,drops=0) for n in ('enp21s0','enp23s0','enp25s0')})))
    return dict(rc=0,timeout=False,interrupted=False)
   c.bounded=bounded;q=QuietObserver(c)
   with self.assertRaises(ValueError):q.observe()
   self.assertTrue(q.quiet());self.assertTrue(q.observe()['pass']);self.assertEqual([x[1] for x in calls],[5,23,5])
 def test_policy_fails(self):
  c=SimpleNamespace(run=lambda _: '[{"addr_info":[{}]}]')
  with self.assertRaises(ValueError):QuietObserver(c).policy()
if __name__=='__main__':unittest.main()
