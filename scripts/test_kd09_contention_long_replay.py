import json,tempfile,unittest
from pathlib import Path
from kd09_contention_long_replay_fixture import build
from replay_kd09_contention_long_trial import replay
from replay_kd09_contention_trial_v2 import replay as short_replay
class LongReplay(unittest.TestCase):
 def test_positive(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t);build(p);r=replay(p);self.assertEqual(r['accounting']['unique']+r['accounting']['missing'],1600000)
   with self.assertRaises(ValueError):short_replay(p)
 def test_mutations(self):
  for name,change in [('native-transcript.json',lambda r:r.update(ack_ns=42499999999)),('trial-result.json',lambda r:r['accounting'].update(missing=719999)),('generator.json',lambda r:r.update(count=100000)),('native-transcript.json',lambda r:r.update(eof_observed=False)),('owner-checks.json',lambda r:r[-1]['inspection'].update(prog_id=99)),('recovery-probes.json',lambda r:r['cases'][0].update(received_hex=[]))]:
   with self.subTest(name=name),tempfile.TemporaryDirectory() as t:
    p=Path(t);build(p);r=json.loads((p/name).read_text());change(r);(p/name).write_text(json.dumps(r))
    with self.assertRaises(ValueError):replay(p)
if __name__=='__main__':unittest.main()
