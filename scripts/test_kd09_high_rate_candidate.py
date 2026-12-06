import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import kd09_high_rate_candidate as candidate
from kd09_sustained_contract import plan

ROOT = Path(__file__).resolve().parents[1]
TRAFFIC = ROOT / 'evidence/kd09-quiesced-five-hardware-v1-2026-10-27'
FIXTURE = ROOT / 'evidence/kd09-fixture-v2-hardware-v1-2026-10-27'

class Candidate(unittest.TestCase):
    def test_actual_pinned_raw_prerequisites(self):
        p = candidate.candidate(TRAFFIC, FIXTURE)
        self.assertEqual(p['nominal_offered_ns'], 1250000000)
        self.assertEqual(p['theoretical_wire_occupancy_bps'], 984320000)
        self.assertFalse(p['measured_wire_rate'])
        self.assertIn('FAIL_RESTORATION', p['prerequisites'][0]['historical_status'])
        self.assertEqual(p['minimum_receive_budget_ns'], 8550000000)
    def test_changed_audit(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / 'audit.json').write_text('{}')
            with self.assertRaises(ValueError): candidate.review(t, 'traffic')
    def test_changed_raw(self):
        original = Path.read_bytes
        def read(path):
            data = original(path)
            return data + b'changed' if 'results' in path.parts else data
        with patch.object(Path, 'read_bytes', read):
            with self.assertRaises(ValueError): candidate.review(TRAFFIC, 'traffic')
    def test_closed_profile_requires_review(self):
        with self.assertRaises(ValueError): plan('kd09-single-80k-100k')
        self.assertEqual(plan('kd09-single-80k-100k', reviewed_1s=True)['requested_pps'],80000)
    def test_swapped_prerequisites(self):
        with self.assertRaises(ValueError): candidate.candidate(FIXTURE, TRAFFIC)

if __name__ == '__main__': unittest.main()
