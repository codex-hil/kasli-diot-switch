import json,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from kd09_cycle_settling_backend import SettlingBackend
from kd09_cycle_baseline_window import qualify
ROOT=Path(__file__).resolve().parents[1]
OWNERS={'enp21s0':41,'enp23s0':42,'enp25s0':43}
class Backend(unittest.TestCase):
 def case(self,fault=None):
  p=ROOT/'evidence/kd09-cycle-hardware-v1-2026-10-27/results';bad=json.loads((p/'transaction/cycle-baseline-1-kd9.json').read_text());good=json.loads((p/'final-ready-window0.json').read_text());ticks=[1];calls=[]
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);b=object.__new__(SettlingBackend);b.directory=root;b.ready={n:dict(deadline_ns=35000000000) for n in OWNERS};b.now=lambda:ticks[0];b.cancelled=lambda:False;b.owners=lambda:OWNERS
   def capture(label,budget,owners):
    i=len(calls);calls.append(i);ticks[0]+=3000000000;c=bad if fault=='exhaust' or i==0 else good
    (root/f'raw-attempt-{i}.json').write_text(json.dumps(c));r=qualify(c);return dict(raw_hex=r['raw_last_hex'],nic={})
   b.io=SimpleNamespace(capture=capture)
   if fault:
    with self.assertRaises(ValueError):b.baseline()
    self.assertFalse((root/'baseline.json').exists());self.assertEqual(len(calls),4)
   else:
    b.baseline();self.assertTrue((root/'baseline.json').exists());self.assertEqual(len(calls),2)
   events=json.loads((root/'settling-events.json').read_text());self.assertEqual(sum(e['status']=='LINK_NOT_READY' for e in events),4 if fault else 1);self.assertEqual(len(list(root.glob('raw-attempt-*'))),len(calls))
 def test_real_failed_window_then_ready_preserves_both(self):self.case()
 def test_four_real_failed_windows_no_baseline(self):self.case('exhaust')
if __name__=='__main__':unittest.main()
