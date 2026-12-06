import json,tempfile,unittest
from pathlib import Path
from kd09_cycle_baseline_window import qualify
from replay_kd09_cycle_settling import replay
ROOT=Path(__file__).resolve().parents[1]
OWNERS={'enp21s0':41,'enp23s0':42,'enp25s0':43};ENDS={n:35000000000 for n in OWNERS}
class Replay(unittest.TestCase):
 def test_archived_failed_then_stable_and_tampered_events(self):
  source=ROOT/'evidence/kd09-cycle-hardware-v1-2026-10-27/results';bad=json.loads((source/'transaction/cycle-baseline-1-kd9.json').read_text());good=json.loads((source/'final-ready-window0.json').read_text())
  with tempfile.TemporaryDirectory() as t:
   d=Path(t);p=d/'trial';p.mkdir();(d/'cycle-baseline-1-kd9.json').write_text(json.dumps(bad));(d/'cycle-baseline-2-kd9.json').write_text(json.dumps(good));(p/'baseline.json').write_text(json.dumps(dict(raw_hex=qualify(good)['raw_last_hex'])))
   events=[dict(attempt=0,status='CAPTURE_INTENT',started_ns=1),dict(attempt=0,status='LINK_NOT_READY',ended_ns=3000000001),dict(attempt=1,status='CAPTURE_INTENT',started_ns=3000000001),dict(attempt=1,status='STABLE_BASELINE_ADMITTED',ended_ns=6000000001)]
   (p/'settling-events.json').write_text(json.dumps(events));self.assertEqual(replay(d,p,ENDS,OWNERS)['attempts'],2)
   events[1]['status']='STABLE_BASELINE_ADMITTED';(p/'settling-events.json').write_text(json.dumps(events))
   with self.assertRaises(ValueError):replay(d,p,ENDS,OWNERS)
   events[1]['status']='LINK_NOT_READY';events[2]['started_ns']=20000000000;events[3]['ended_ns']=23000000000;(p/'settling-events.json').write_text(json.dumps(events))
   with self.assertRaises(ValueError):replay(d,p,ENDS,OWNERS)
if __name__=='__main__':unittest.main()
