"""Synthetic pure10s accounting, no device access."""
import unittest
from copy import deepcopy
from kd09_contention_long_contract import plan,grade,SOURCES,FIELDS
from kd09_contention_contract import grade as short_grade
class Long(unittest.TestCase):
 def fixture(self):
  g=dict(count=800000,size_without_fcs=1514,requested_pps=80000,errors=0,started_ns=1000000000,ended_ns=11000000000,command_ns=10500000000)
  r=dict.fromkeys(FIELDS,0);r.update(expected=800000,unique=440000,missing=360000)
  probes=[]
  for s,mac in zip(SOURCES,('00c08801f642','00c08801f644')):
   f='00c08801f640'+mac+'88b5'+'00'*46;probes.append(dict(source=s,sent_hex=f,received_hex=[f]))
  return dict(generators={s:dict(g) for s in SOURCES},streams={s:dict(r) for s in SOURCES},rx_delta=[0,800000,800000],tx_delta=[720000,0,0],link_reset_clean=True,recovery=probes)
 def test_positive_and_legacy_refusal(self):
  r=grade(plan(),**self.fixture());self.assertEqual((r['unique'],r['missing']),(880000,720000));self.assertEqual(plan()['native_receive_ms'],35000)
  self.assertEqual((plan()['nominal_offered_ns'],plan()['minimum_overlap_ns'],plan()['maximum_command_ns']),(10000000000,9000000000,12000000000))
  with self.assertRaises(ValueError):short_grade(plan(),**self.fixture())
 def test_corruptions(self):
  for change in [lambda x:x['generators'][SOURCES[0]].update(count=100000),lambda x:x['generators'][SOURCES[0]].update(ended_ns=2250000000),lambda x:x['generators'][SOURCES[1]].update(started_ns=11000000001,ended_ns=21000000001),lambda x:x.update(tx_delta=[719999,0,0]),lambda x:x.update(rx_delta=[17,800000,800000]),lambda x:x['streams'][SOURCES[0]].update(duplicates=1),lambda x:x.update(link_reset_clean=False)]:
   x=self.fixture();change(x)
   with self.assertRaises(ValueError):grade(plan(),**x)
if __name__=='__main__':unittest.main()
