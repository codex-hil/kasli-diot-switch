#!/usr/bin/env python3
import copy,csv,unittest
from pathlib import Path
from review_full11_reset_fanout import validate,SOURCE,DESTINATIONS
class ResetReview(unittest.TestCase):
 def rows(self):
  path=Path(__file__).resolve().parents[1]/'evidence/full11-wrap-v1-2026-10-23/reset_fanout.tsv'
  with path.open() as f:return list(csv.DictReader(f,delimiter='\t'))
 def test_actual_routed_evidence(self):self.assertEqual(len(validate(self.rows())),4)
 def test_packet_data_in_reset_cone_rejected(self):
  rows=self.rows();rows[1]['startpoints']+=',packet_data_reg/C'
  with self.assertRaises(AssertionError):validate(rows)
 def test_broken_release_chain_rejected(self):
  rows=self.rows();next(r for r in rows if r['kind']=='chain' and r['object']==SOURCE)['startpoints']='wrong_register/C'
  with self.assertRaises(AssertionError):validate(rows)
 def test_wrong_clock_or_attribute_rejected(self):
  for field,value in [('clock_net','other_port_clk'),('ASYNC_REG','0')]:
   rows=self.rows();next(r for r in rows if r['object']==DESTINATIONS[0])[field]=value
   with self.assertRaises(AssertionError):validate(rows)
if __name__=='__main__':unittest.main(verbosity=2)
