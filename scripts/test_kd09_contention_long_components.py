"""Synthetic kernel/native/timing component checks, no device callbacks."""
import json,unittest
from kd09_contention_long_generator import normalize,PROFILE,SOURCES
from kd09_contention_long_transcript import Transcript
from kd09_contention_transcript import Transcript as Short
from kd09_contention_long_deadlines import generation,post_pressure
from panel_pktgen_calibrate import validate

def record():
 text='Current:\n     pkts-sofar: 800000  errors: 0\n     started: 1000000us stopped: 11000000us idle: 8000000us\nResult: OK: 10000000(c2000000+d8000000) usec, 800000 (1514byte,0frags)\n  80000pps 968Mb/sec (968960000bps) errors: 0\n'
 return dict(status='CALIBRATION_CAPTURED_NOT_FORWARDING_SIGNOFF',cleanup='owned pktgen module unloaded',profile=PROFILE,mode='fanin',pairs=[[s,'enp21s0'] for s in SOURCES],count=800000,size_without_fcs=1514,requested_pps=80000,generator_cpu_assignment=[dict(source=s,cpu=i) for i,s in enumerate(SOURCES)],generator_results={'/proc/net/pktgen/'+s+'@kasli':text for s in SOURCES})
def rows():
 data=[]
 for i,mac in enumerate(('00:c0:88:01:f6:42','00:c0:88:01:f6:44')):
  data.append(dict(source_index=i,source_mac=mac,expected=800000,unique=440000,missing=360000,duplicates=0,reordered=0,invalid_sequence=0,foreign=0,wrong_source=0,malformed_frames=0))
 data+=[dict(two_source_status='INCOMPLETE',integrity=True,both_progress=True,missing=720000,unclaimed_foreign=0,unclaimed_wrong_source=0,unclaimed_malformed=0),dict(status='OBSERVED_TWO_SOURCE_RX',stage='pre_detach_snapshot',zero_copy=True,statistics_valid=True,cleanup_ok=True,packets=880000,bytes=1332320000,malformed=0,rx_dropped=0,rx_invalid_descs=0,rx_ring_full=0)]
 return data
class Components(unittest.TestCase):
 def test_generator(self):
  validate('enp23s0','enp21s0',800000,1514,80000,PROFILE,'fanin')
  self.assertEqual(normalize(record(),0,10500000000)[SOURCES[0]]['ended_ns'],11000000000)
  for count,size,profile in [(800000,1514,None),(100000,1514,PROFILE),(800000,60,PROFILE)]:
   with self.assertRaises(ValueError):validate('enp23s0','enp21s0',count,size,80000,profile,'fanin')
 def test_generator_faults(self):
  for a,b in [('errors: 0','errors: 1'),('800000','100000'),('10000000(c2000000+d8000000)','1250000(c250000+d1000000)'),('11000000us','11000010us')]:
   r=record();path=next(iter(r['generator_results']));r['generator_results'][path]=r['generator_results'][path].replace(a,b)
   with self.assertRaises(ValueError):normalize(r,0,10500000000)
  with self.assertRaises(ValueError):normalize(record(),0,12000000001)
 def ready(self,t):
  for line in ('OWNERSHIP_CANDIDATE 42 5','RX_DEADLINE_NS 35000000000','READY_ZERO_COPY','RX_FINISHED_ATTACHED'):t.feed(line)
  t.ack(42)
 def test_transcript(self):
  t=Transcript();self.ready(t)
  for row in rows():t.feed(json.dumps(row))
  self.assertEqual(t.finish(0)[SOURCES[0]]['expected'],800000)
  old=Short();self.ready(old)
  with self.assertRaises(ValueError):old.feed(json.dumps(rows()[0]))
 def test_bad_bytes_and_exit(self):
  for f in ('bytes','exit'):
   t=Transcript();self.ready(t);data=rows()
   if f=='bytes':data[-1]['bytes']-=1
   with self.assertRaises(ValueError):
    for row in data:t.feed(json.dumps(row))
    t.finish(1 if f=='exit' else 0)
 def test_deadlines(self):
  kw=dict(owned=42,observed_owner=42,attached=True,baseline_settled=True)
  self.assertEqual(generation(21700000000,35000000000,**kw)['generator_deadline_ns'],33700000000)
  with self.assertRaises(ValueError):generation(21700000001,35000000000,**kw)
  kw.pop('baseline_settled');self.assertEqual(post_pressure(35000000000,35000000000,stage='FINISHED_ATTACHED',**kw)['private_ack_deadline_ns'],43700000000)
if __name__=='__main__':unittest.main()
