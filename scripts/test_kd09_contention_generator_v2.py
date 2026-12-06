"""Exact real failedV1 raw kernel fixture, plus error-layout rejection controls."""
import copy,json,unittest
from pathlib import Path
from kd09_contention_generator_v2 import normalize
from kd09_contention_generator import normalize as old
ROOT=Path(__file__).resolve().parents[1]
TRIAL=ROOT/'evidence/kd09-contention-hardware-v1-2026-10-31/results/transaction/contention-stage/trial'
def actual():return json.loads((TRIAL/'generator.json').read_text())
def times():
 r=json.loads((TRIAL/'trial-result.json').read_text());return r['generator_started_ns'],r['generator_ended_ns']
class Parser(unittest.TestCase):
 def test_actual_two_error_fields(self):
  record=actual();r=normalize(record,*times());self.assertEqual({x['count'] for x in r.values()},{100000})
  with self.assertRaises(ValueError):old(record,*times())
 def test_field_mutations(self):
  changes=[lambda t:t.replace('errors: 0','errors: 1',1),
   lambda t:t.rsplit('errors: 0',1)[0]+'errors: 1\n',
   lambda t:t+'\nerrors: 0\n',
   lambda t:t.replace('pkts-sofar: 100000','pkts-sofar: 99999'),
   lambda t:t.replace('pkts-sofar: 100000  errors: 0','pkts-sofar: 100000'),
   lambda t:t+'\n     pkts-sofar: 100000  errors: 0\n',
   lambda t:'errors: 0\n'+t.replace('errors: 0','counter: 0',1),
   lambda t:t.replace('1250190(c176601+d1073589)','1000(c500+d500)'),
   lambda t:t.replace('stopped: 709010077341us','stopped: 709010077351us')]
  for i,change in enumerate(changes):
   with self.subTest(case=i):
    r=actual();p=next(iter(r['generator_results']));r['generator_results'][p]=change(r['generator_results'][p])
    with self.assertRaises(ValueError):normalize(r,*times())
if __name__=='__main__':unittest.main()
