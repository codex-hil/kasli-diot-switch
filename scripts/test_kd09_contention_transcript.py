import json,unittest
from kd09_contention_transcript import Transcript
from afxdp_two_source_transcript import Transcript as Legacy

class Native(unittest.TestCase):
 def rows(self):
  rows=[dict(source_index=i,source_mac=mac,expected=100000,unique=55000,missing=45000,
    duplicates=0,reordered=0,invalid_sequence=0,foreign=0,wrong_source=0,malformed_frames=0)
    for i,mac in enumerate(('00:c0:88:01:f6:42','00:c0:88:01:f6:44'))]
  rows += [dict(two_source_status='INCOMPLETE',integrity=True,both_progress=True,missing=90000,
    unclaimed_foreign=0,unclaimed_wrong_source=0,unclaimed_malformed=0),
    dict(status='OBSERVED_TWO_SOURCE_RX',stage='pre_detach_snapshot',zero_copy=True,
    packets=110000,bytes=166540000,malformed=0,statistics_valid=True,rx_dropped=0,
    rx_invalid_descs=0,rx_ring_full=0,cleanup_ok=True)]
  return rows
 def ready(self,t):
  for s in ('OWNERSHIP_CANDIDATE 42 5','RX_DEADLINE_NS 20000000000','READY_ZERO_COPY','RX_FINISHED_ATTACHED'):t.feed(s)
  t.ack(42)
 def test_positive(self):
  t=Transcript();self.ready(t)
  for r in self.rows():t.feed(json.dumps(r))
  self.assertEqual(t.finish(0)['enp23s0']['expected'],100000)
 def test_legacy_refuses(self):
  t=Legacy(Transcript().sources,5);self.ready(t)
  with self.assertRaises(ValueError):t.feed(json.dumps(self.rows()[0]))
 def test_bad_results(self):
  for key,value in (('bytes',1),('rx_dropped',1),('cleanup_ok',False),('packets',1)):
   with self.subTest(key=key):
    t=Transcript();self.ready(t);rows=self.rows();rows[-1][key]=value
    with self.assertRaises(ValueError):
     for r in rows:t.feed(json.dumps(r))
     t.finish(0)
 def test_private_ack(self):
  t=Transcript()
  with self.assertRaises(ValueError):t.ack(42)
  for s in ('OWNERSHIP_CANDIDATE 42 5','RX_DEADLINE_NS 20000000000','READY_ZERO_COPY','RX_FINISHED_ATTACHED'):t.feed(s)
  with self.assertRaises(ValueError):t.feed(json.dumps(self.rows()[0]))
 def test_count(self):
  t=Transcript();self.ready(t);r=self.rows()[0];r.update(expected=100,unique=55,missing=45)
  with self.assertRaises(ValueError):t.feed(json.dumps(r))
 def test_incomplete_exit(self):
  t=Transcript();self.ready(t)
  with self.assertRaises(ValueError):t.finish(0)
 def test_duplicate_json(self):
  t=Transcript();self.ready(t)
  with self.assertRaises(ValueError):t.feed('{"source_index":0,"source_index":0}')

if __name__=='__main__':unittest.main()
