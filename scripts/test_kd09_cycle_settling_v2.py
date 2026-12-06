import json,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
import test_kd09_cycle_transaction as fixture
import test_kd09_cycle_executor as lifecycle
from kd09_cycle_transaction import execute
from kd09_cycle_executor import execute as run_cycle
from kd09_cycle_settling_backend import SettlingBackend
from kd09_cycle_baseline_window import qualify
ROOT=Path(__file__).resolve().parents[1]
class V2(unittest.TestCase):
 def case(self,fault=None):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t);b=fixture.Model();child=lifecycle.Model(fault);raw=ROOT/'evidence/kd09-cycle-hardware-v1-2026-10-27/results'
   bad=json.loads((raw/'transaction/cycle-baseline-1-kd9.json').read_text());good=json.loads((raw/'final-ready-window0.json').read_text());calls=[]
   adapter=object.__new__(SettlingBackend);adapter.directory=p;adapter.ready={n:dict(deadline_ns=35000000000) for n in child.owners()};adapter.now=child.now;adapter.cancelled=child.cancelled;adapter.owners=child.owners
   def capture(label,budget,owners):
    i=len(calls);calls.append(i);child.t+=3000000000;c=bad if fault=='exhaust' or i==0 else good
    (p/f'raw-{i}.json').write_text(json.dumps(c));q=qualify(c);return dict(raw_hex=q['raw_last_hex'],nic={})
   adapter.io=SimpleNamespace(capture=capture);child.baseline=adapter.baseline
   original_generate=child.generate
   def generate(admission):
    started=child.t;record=original_generate(admission);child.t=started+11000000000;return record
   child.generate=generate
   def trial():
    r=run_cycle(child);r.update(profile='kd09-cycle-800k-80k-10s',calibration_frames=3000,proof_frames=3000);return r
   b.run_cycle_trial=trial;r=execute(b,p/'journal.json')
   self.assertEqual(b.undone,list(reversed(b.applied)));self.assertEqual(len(b.undone),12)
   return child,r
 def test_settled_stage_then_v2_restore(self):
  c,r=self.case();self.assertTrue(r['status'].startswith('PASS_CYCLE'));self.assertEqual(c.generated,1)
 def test_exhaustion_no_load_restores(self):
  c,r=self.case('exhaust');self.assertEqual(c.generated,0);self.assertEqual(r['status'],'FAIL_TEST_RESTORED');self.assertFalse(r['retain_leases'])
 def test_unknown_cleanup_retains_even_after_restore(self):
  c,r=self.case('cleanup');self.assertTrue(r['retain_leases']);self.assertTrue(r['child_cleanup_unknown']);self.assertEqual(len(r['restore_observations']),2)
if __name__=='__main__':unittest.main()
