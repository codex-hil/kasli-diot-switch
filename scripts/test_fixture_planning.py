#!/usr/bin/env python3
"""Offline checks of isolation,wire budget and fake sysfs PCIe ancestry."""
import json
from pathlib import Path
import tempfile
import unittest
from plan_vlan_fixture import ROOT, make_plan
from collect_ekf_inventory import pci_path, shared_upstream


class FixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.target = json.loads((ROOT / 'TARGET_CONFIGURATION.json').read_text())

    def test_ring_isolates_each_dut_port(self):
        p = make_plan(self.target)
        self.assertEqual(p['physical_ports'], 11)
        self.assertNotIn('SFP3', [x['connector'] for x in p['ports']])
        self.assertEqual(len({x['source_mac'] for x in p['ports']}), 11)
        for port in p['ports']:
            self.assertEqual(port['members'], ['EKF_TAGGED_TRUNK', port['connector']])
            self.assertFalse(port['dut_frames_tagged'])
        flows = p['known_unicast_ring']
        self.assertEqual({f['tx_vlan'] for f in flows}, {f['rx_vlan'] for f in flows})
        self.assertTrue(all(f['tx_vlan'] != f['rx_vlan'] for f in flows))
        self.assertEqual(flows[-1]['expected_egress'], flows[0]['ingress'])

    def test_selected_sfp_connectors_keep_real_indices(self):
        p = make_plan(self.target, ['SFP0', 'SFP2'])
        self.assertEqual([x['dut_index'] for x in p['ports']], [8, 10])
        self.assertEqual([x['source_mac'] for x in p['ports']],
                         ['02:4b:44:00:00:09', '02:4b:44:00:00:0b'])

    def test_minimum_frame_and_tag_budget(self):
        b = make_plan(self.target)['calculated_wire_budget']
        self.assertAlmostEqual(b['pps_each_dut_at_line_rate'], 1e9 / (84 * 8))
        self.assertAlmostEqual(b['trunk_bps_each_direction_for_all_dut_ports_at_line_rate'], 11e9 * 88 / 84)
        self.assertFalse(b['all_ports_line_rate_fits_trunk_bandwidth'])
        # A1Gb/s tagged trunk cannot fill even one untagged1Gb/s port at this size.
        self.assertEqual(b['max_simultaneous_dut_line_rate_ports_by_trunk_only'], 0)

    def test_uplink_capacity_does_not_ignore_vlan_overhead(self):
        b10 = make_plan(self.target, trunk_gbps='10')['calculated_wire_budget']
        b25 = make_plan(self.target, trunk_gbps='25')['calculated_wire_budget']
        self.assertEqual(b10['max_simultaneous_dut_line_rate_ports_by_trunk_only'], 9)
        self.assertFalse(b10['all_ports_line_rate_fits_trunk_bandwidth'])
        self.assertTrue(b25['all_ports_line_rate_fits_trunk_bandwidth'])
        self.assertEqual(b25['max_simultaneous_dut_line_rate_ports_by_trunk_only'], 11)

    def test_broadcast_receive_amplification(self):
        b = make_plan(self.target)['calculated_wire_budget']
        self.assertAlmostEqual(b['one_ingress_broadcast_dut_wire_bps_max_by_trunk_rx_only'], 1e9 / 10 * 84 / 88)

    def test_maximum_frame_tag_is_preserved(self):
        p = make_plan(self.target, frame_bytes=1518)
        self.assertEqual(p['tagged_trunk_frame_bytes_including_fcs'], 1522)
        self.assertAlmostEqual(p['calculated_wire_budget']['trunk_bps_each_direction_for_all_dut_ports_at_line_rate'], 11e9 * 1542 / 1538)

    def test_rejects_invalid_or_excluded_configuration(self):
        for args in [dict(connectors=['SFP3', 'SFP0']), dict(connectors=['SFP0']),
                     dict(connectors=['SFP0', 'SFP0']), dict(frame_bytes=63),
                     dict(frame_bytes=1519), dict(trunk_gbps='0'), dict(vlan_base=4090)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                make_plan(self.target, **args)

    def test_pci_ancestry_and_shared_uplink(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'pci0000:00' / '0000:00:01.0'
            bridge = root / '0000:01:00.0'
            nics = [bridge / '0000:02:00.0', bridge / '0000:03:00.0']
            for nic in nics:
                nic.mkdir(parents=True)
                (nic / 'vendor').write_text('0x8086\n')
                (nic / 'current_link_width').write_text('1\n')
            (bridge / 'current_link_width').write_text('4\n')
            (bridge / 'current_link_speed').write_text('5.0 GT/s PCIe\n')
            interfaces = {f'eth{i}': {'pci_path_endpoint_to_root': pci_path(nic)}
                          for i, nic in enumerate(nics)}
            first = interfaces['eth0']['pci_path_endpoint_to_root']
            self.assertEqual([x['address'] for x in first],
                             ['0000:02:00.0', '0000:01:00.0', '0000:00:01.0'])
            self.assertEqual(first[0]['current_link_width'], '1')
            self.assertEqual(first[1]['current_link_width'], '4')
            self.assertEqual(first[1]['current_link_speed'], '5.0 GT/s PCIe')
            self.assertIsNone(first[2]['current_link_width'])
            self.assertEqual(shared_upstream(interfaces),
                             {'0000:00:01.0': ['eth0', 'eth1'],
                              '0000:01:00.0': ['eth0', 'eth1']})

    def test_missing_or_virtual_device_is_not_claimed_as_pcie(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(pci_path(Path(tmp) / 'virtual' / 'eth0' / 'device'), [])
            self.assertEqual(pci_path(Path(tmp) / '0000:00:14.0' / 'usb1' / '1-1'), [])
        self.assertEqual(shared_upstream({}), {})


if __name__ == '__main__':
    unittest.main(verbosity=2)
