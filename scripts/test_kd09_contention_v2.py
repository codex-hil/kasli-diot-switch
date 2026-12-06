"""V2 coupled lifecycle/replay, synthetic callbacks/raw except real kernel text."""
import json,tempfile,unittest
from pathlib import Path
from kd09_contention_executor_v2 import execute
from test_kd09_contention_executor import Backend
import test_kd09_contention_generator_v2 as kernel_fixture
from kd09_contention_replay_fixture import build
from kd09_contention_generator_v2 import normalize
from replay_kd09_contention_trial_v2 import replay
from audit_kd09_contention import audit
ROOT=Path(__file__).resolve().parents[1]
class Model(Backend):
 def generate(self,p,end):super().generate(p,end);return kernel_fixture.actual()
class V2(unittest.TestCase):
 def test_lifecycle_positive_and_failures(self):
  for fault in (None,'foreign','generator-late','recovery-invalid','cleanup'):
   b=Model(fault);r=execute(b)
   with self.subTest(fault=fault):
    self.assertEqual(r['generator_parser_version'],2)
    if fault is None:self.assertTrue(r['status'].startswith('PASS_'));self.assertEqual(b.acks,[42])
    else:self.assertFalse(r['status'].startswith('PASS_'))
 def test_synthetic_replay_with_real_generator_text(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t);build(p);(p/'generator.json').write_text(json.dumps(kernel_fixture.actual()))
   r=json.loads((p/'trial-result.json').read_text());r['generator_parser_version']=2
   g=normalize(kernel_fixture.actual(),r['generator_started_ns'],r['generator_ended_ns'])
   r['accounting']['observed_overlap_ns']=min(x['ended_ns'] for x in g.values())-max(x['started_ns'] for x in g.values())
   (p/'trial-result.json').write_text(json.dumps(r));self.assertEqual(replay(p)['accounting']['missing'],90000)
   r.pop('generator_parser_version');(p/'trial-result.json').write_text(json.dumps(r))
   with self.assertRaises(ValueError):replay(p)
 def test_v1_failure_unchanged(self):
  p=ROOT/'evidence/kd09-contention-hardware-v1-2026-10-31'
  self.assertEqual(audit(p),json.loads((p/'audit.json').read_text()))
if __name__=='__main__':unittest.main()
