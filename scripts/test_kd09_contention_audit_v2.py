import json,tempfile,unittest
from pathlib import Path
import test_kd09_contention_audit as whole_fixture
import test_kd09_contention_generator_v2 as kernel_fixture
from kd09_contention_generator_v2 import normalize
from audit_kd09_contention_v2 import audit
class WholeV2(unittest.TestCase):
 def test_positive_and_version_conflict(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t);whole_fixture.fixture(p);d=p/'results/transaction/contention-stage/trial'
   g=kernel_fixture.actual();(d/'generator.json').write_text(json.dumps(g))
   r=json.loads((d/'trial-result.json').read_text());r['generator_parser_version']=2
   rows=normalize(g,r['generator_started_ns'],r['generator_ended_ns'])
   r['accounting']['observed_overlap_ns']=min(x['ended_ns'] for x in rows.values())-max(x['started_ns'] for x in rows.values())
   (d/'trial-result.json').write_text(json.dumps(r));state=p/'results/transaction/disconnected-result.json'
   s=json.loads(state.read_text());s['test_result']['accounting']=r['accounting'];state.write_text(json.dumps(s));whole_fixture.rehash(p)
   self.assertEqual(audit(p)['status'],'PASS_SYNTHETIC_CONTENTION_ARCHIVE_REPLAY')
   r['generator_parser_version']=1;(d/'trial-result.json').write_text(json.dumps(r));whole_fixture.rehash(p)
   with self.assertRaises(ValueError):audit(p)
if __name__=='__main__':unittest.main()
