import json,unittest
from kd09_single_transcript import Transcript
from kd09_sustained_contract import plan
class Parser(unittest.TestCase):
 def run_case(self,fault=None,count=20000):
  p=plan('kd09-single-1s-20k' if count==20000 else 'kd09-single-5s-20k',reviewed_1s=True);t=Transcript(p,5)
  notices=['OWNERSHIP_CANDIDATE 42 5','RX_DEADLINE_NS 20000000000','READY_ZERO_COPY','RX_FINISHED_ATTACHED']
  if fault=='interface':notices[0]='OWNERSHIP_CANDIDATE 42 6'
  if fault=='startup':notices.pop(2)
  for n in notices:t.feed(n)
  seq=dict(sequence_status='PASS_SEQUENCES',expected=count,unique=count,missing=0,duplicates=0,reordered=0,invalid_sequence=0,foreign=0,wrong_source=0,malformed_frames=0)
  final=dict(status='PASS_RX_PROBE',stage='pre_detach_snapshot',zero_copy=True,statistics_valid=True,cleanup_ok=True,packets=count,bytes=count*1514,malformed=0,rx_dropped=0,rx_invalid_descs=0,rx_ring_full=0)
  if fault=='early':t.feed(json.dumps(seq))
  t.ack(observed_owner=43 if fault=='owner' else 42,now_ns=29_000_000_001 if fault=='late' else 20_000_000_000)
  if fault=='doubleack':t.ack(observed_owner=42,now_ns=20_000_000_000)
  if fault in ('duplicates','reordered','wrong_source','malformed_frames'):seq[fault]=1
  if fault=='count':seq['expected']-=1
  if fault=='bool':seq['unique']=True
  if fault=='background':seq['foreign']=17
  if fault=='cleanup':final['cleanup_ok']=False
  if fault=='stats':final['statistics_valid']=False
  if fault=='kernel':final['rx_ring_full']=1
  if fault=='packets':final['packets']-=1
  if fault=='bytes':final['bytes']-=1
  text=json.dumps(seq)
  if fault=='duplicatekey':text=text[:-1]+',"unique":20000}'
  t.feed(text)
  if fault!='truncated':t.feed(json.dumps(final))
  if fault=='extra':t.feed('{}')
  return t.finish(1 if fault=='crash' else 0)
 def test_positive(self):
  for n in (20000,100000):self.assertEqual(self.run_case(count=n)['unique'],n)
 def test_failures(self):
  for f in ('interface','startup','early','owner','late','doubleack','duplicates','reordered','wrong_source','malformed_frames','count','bool','background','cleanup','stats','kernel','packets','bytes','duplicatekey','truncated','extra','crash'):
   with self.subTest(fault=f),self.assertRaises(ValueError):self.run_case(f)
if __name__=='__main__':unittest.main()
