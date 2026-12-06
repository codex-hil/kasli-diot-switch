#!/usr/bin/env python3
import unittest
from summarize_fifo_observer import summarize
class Summary(unittest.TestCase):
 def test_threshold_samples_and_completed_stalls(self):
  text="""prefix FIFO_CREDITS :u@fifo_packet(fifo_packet_observed): committed_used=190 pending=1 depth=256 word_bytes=8 overflow='0'
prefix FIFO_CREDITS :u@fifo_packet(fifo_packet_observed): committed_used=200 pending=2 depth=256 word_bytes=8 overflow='1'
prefix FIFO_STALL :u@fifo_packet(fifo_packet_observed): max_completed_cycles=32
prefix FIFO_STALL :v@fifo_packet(fifo_packet_observed): max_completed_cycles=14
"""
  d=summarize(text)['instances'];self.assertEqual(len(d),2)
  u=d[':u@fifo_packet(fifo_packet_observed)']
  self.assertEqual(u['largest_reported_committed_words'],200)
  self.assertEqual(u['largest_completed_stall_cycles'],32)
  self.assertEqual(u['overflow_reports'],1);self.assertEqual(u['credit_reports'],2)
 def test_no_observation_is_not_coverage(self):
  self.assertEqual(summarize('All tests completed.')['instances'],{})
if __name__=='__main__':unittest.main(verbosity=2)
