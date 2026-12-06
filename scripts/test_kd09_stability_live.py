import sys,time,unittest
from pathlib import Path
from unittest.mock import patch
from kd09_stability_live import read_only,StabilityCollector
class Collector(unittest.TestCase):
 def test_commands(self):
  base=Path('/frozen/scripts');out=Path('/evidence')
  for cmd in (['nmcli','-t','-f','GENERAL','device','show','enp21s0'],['ip','-j','route','get','192.168.2.107'],[sys.executable,str(base/'collect_ekf_isolation_preflight.py'),'--execute','--lock-fd','0','--output',str(out/'stability-0-inventory.json')]):self.assertTrue(read_only(cmd,base,out))
  for cmd in (['nmcli','device','set','enp21s0','managed','no'],['sysctl','-w','x=1'],['ip','link','set','dev','enp21s0','down'],['modprobe','pktgen'],['python3','other.py']):self.assertFalse(read_only(cmd,base,out))
 def obj(self):
  c=object.__new__(StabilityCollector);c.base=Path('/frozen/scripts');c.directory=Path('/evidence');c.deadline=90_000_000_000;return c
 def test_budget_clipping(self):
  c=self.obj()
  with patch('kd09_stability_live.time.monotonic_ns',return_value=80_000_000_000),patch('kd09_disconnected_live.LiveCollector.bounded',return_value={}) as call:
   c.bounded(['ip','-j','route','get','192.168.2.107'],0,45);self.assertEqual(call.call_args.args[-1],8)
 def test_expired_and_write_rejected_before_dispatch(self):
  c=self.obj()
  with patch('kd09_disconnected_live.LiveCollector.bounded') as call:
   with self.assertRaises(ValueError):c.bounded(['sysctl','-w','x=1'],0,6)
   with patch('kd09_stability_live.time.monotonic_ns',return_value=c.deadline),self.assertRaises(TimeoutError):c.bounded(['ip','-j','route','get','192.168.2.107'],0,6)
   call.assert_not_called()
if __name__=='__main__':unittest.main()
