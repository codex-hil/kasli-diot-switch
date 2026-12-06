import json,tempfile,unittest
from pathlib import Path
from kd09_contention_replay_fixture import build
from replay_kd09_contention_trial import replay
class Replay(unittest.TestCase):
 def test_synthetic_positive(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t);build(p);self.assertEqual(replay(p)['accounting']['missing'],90000)
 def test_mutants(self):
  mutants=[('native-transcript.json',lambda r:r.update(ack_ns=27499999999)),
           ('native-transcript.json',lambda r:r.update(returncode=1)),
           ('native-transcript.json',lambda r:r['lines'].append('extra')),
           ('generator.json',lambda r:r.update(count=100)),
           ('trial-result.json',lambda r:r['accounting'].update(missing=89999)),
           ('recovery-probes.json',lambda r:r.update(started_ns=23999999999)),
           ('recovery-probes.json',lambda r:r['cases'][0].update(received_hex=[])),
           ('recovery.json',lambda r:r['nic']['enp21s0']['stats'].update(rx_errors=1)),
           ('pressure.json',lambda r:r['capture'].update(raw_hex='00'+r['capture']['raw_hex'][2:])),
           ('baseline-events.json',lambda r:r.append(dict(attempt=1,status='STABLE')))]
  for name,change in mutants:
   with self.subTest(name=name),tempfile.TemporaryDirectory() as t:
    p=Path(t);build(p);r=json.loads((p/name).read_text());change(r);(p/name).write_text(json.dumps(r))
    with self.assertRaises((ValueError,FileNotFoundError)):replay(p)
if __name__=='__main__':unittest.main()
