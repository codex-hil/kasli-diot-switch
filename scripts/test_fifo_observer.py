#!/usr/bin/env python3
import unittest
from pathlib import Path
from make_fifo_observer import instrument, OBSERVER, MARKER, architecture_only

class Observer(unittest.TestCase):
    def test_exact_source_preservation(self):
        root = Path(__file__).resolve().parents[1]
        source = (root / 'adapters/satcat5/fifo_packet.vhd').read_text()
        clone = instrument(source)
        self.assertEqual(clone.replace('\n' + OBSERVER, '', 1), source)
        self.assertEqual(clone.count('observe_credits : process'), 1)
        self.assertEqual(clone.count('observe_stalls : process'), 1)
        # No signal assignments or waits may affect the simulated design.
        self.assertNotIn('<=', OBSERVER)
        self.assertNotIn('wait ', OBSERVER)
    def test_architecture_only(self):
        root = Path(__file__).resolve().parents[1]
        source = (root / 'adapters/satcat5/fifo_packet.vhd').read_text()
        clone = architecture_only(source)
        self.assertNotIn('entity fifo_packet is', clone)
        original_arch = source.split('architecture fifo_packet of fifo_packet is', 1)[1]
        cloned_arch = clone.split('architecture fifo_packet_observed of fifo_packet is', 1)[1].replace('end fifo_packet_observed;', 'end fifo_packet;')
        self.assertEqual(cloned_arch.replace('\n' + OBSERVER, '', 1), original_arch)
    def test_reject_wrong_source(self):
        for source in ['', MARKER + MARKER]:
            with self.assertRaises(ValueError):
                instrument(source)

if __name__ == '__main__':
    unittest.main(verbosity=2)
