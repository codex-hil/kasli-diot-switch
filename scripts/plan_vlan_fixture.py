#!/usr/bin/env python3
"""Generate an offline VLAN test-fixture plan. Never configures a host or switch."""
import argparse
import json
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def make_plan(target, connectors=None, trunk_gbps='1', frame_bytes=64, vlan_base=101):
    mapping = target['physical_mapping']
    selected = connectors or [p['connector'] for p in mapping]
    if len(selected) < 2 or len(set(selected)) != len(selected):
        raise ValueError('Select at least two distinct physical connectors')
    by_name = {p['connector']: p for p in mapping}
    if any(name not in by_name for name in selected):
        raise ValueError('Unknown or excluded connector; SFP3 is not a test port')
    if not 64 <= frame_bytes <= 1518:
        raise ValueError('Frame size must be64..1518 bytes, including untagged FCS')
    if vlan_base < 1 or vlan_base + len(selected) - 1 > 4093:
        raise ValueError('Test VLANs must fit1..4093;4094 is reserved as unused native VLAN')
    rate = Fraction(str(trunk_gbps)) * 1_000_000_000
    if rate <= 0:
        raise ValueError('Trunk rate must be positive')
    n = len(selected)
    # Explicit fixed-size payload: inserting802.1Q adds4 bytes, without shrinking padding.
    dut_wire_bytes = frame_bytes + 8 + 12
    trunk_wire_bytes = dut_wire_bytes + 4
    required_each = Fraction(1_000_000_000 * trunk_wire_bytes, dut_wire_bytes)
    ports = []
    for offset, name in enumerate(selected):
        physical = by_name[name]
        ports.append({
            'connector': name, 'dut_index': physical['index'], 'vlan': vlan_base + offset,
            'source_mac': f"02:4b:44:00:00:{physical['index'] + 1:02x}",
            'switch_access_port': None,
            'members': ['EKF_TAGGED_TRUNK', name],
            'dut_frames_tagged': False,
        })
    flows = []
    for offset, source in enumerate(ports):
        destination = ports[(offset + 1) % n]
        flows.append({
            'tx_vlan': source['vlan'], 'rx_vlan': destination['vlan'],
            'source_mac': source['source_mac'], 'destination_mac': destination['source_mac'],
            'ingress': source['connector'], 'expected_egress': destination['connector'],
        })
    return {
        'schema_version': 1, 'status': 'OFFLINE_PLAN_NOT_CONFIGURED_OR_MEASURED',
        'target_part': target['fpga'], 'logical_cpu_port_tested': False,
        'physical_ports': n, 'excluded_connectors': target['excluded_connectors'],
        'trunk_gbps_each_direction': float(rate / 1_000_000_000),
        'frame_bytes_including_untagged_fcs': frame_bytes,
        'tagged_trunk_frame_bytes_including_fcs': frame_bytes + 4,
        'unused_native_vlan': 4094, 'switch_model': None, 'host_interface': None,
        'ports': ports, 'known_unicast_ring': flows,
        'calculated_wire_budget': {
            'kind': 'ARITHMETIC_NOT_MEASUREMENT',
            'pps_each_dut_at_line_rate': float(Fraction(1_000_000_000, 8 * dut_wire_bytes)),
            'pps_all_dut_ingresses_at_line_rate': float(Fraction(n * 1_000_000_000, 8 * dut_wire_bytes)),
            'trunk_bps_each_direction_for_all_dut_ports_at_line_rate': float(n * required_each),
            'all_ports_line_rate_fits_trunk_bandwidth': rate >= n * required_each,
            'max_simultaneous_dut_line_rate_ports_by_trunk_only': min(n, int(rate // required_each)),
            'equal_share_dut_wire_bps_each_max_by_trunk_only': float(min(Fraction(1_000_000_000), rate / n * dut_wire_bytes / trunk_wire_bytes)),
            'one_ingress_broadcast_dut_wire_bps_max_by_trunk_rx_only': float(min(Fraction(1_000_000_000), rate / (n - 1) * dut_wire_bytes / trunk_wire_bytes)),
        },
        'required_fixture_properties': [
            'Each test VLAN has exactly the tagged EKF trunk and one DUT access port',
            'No inter-VLAN routing or host bridging/forwarding',
            'All test VLANs tagged on trunk; unused native VLAN has no DUT member',
            'Capture switch/NIC drops and pause counters; account for offloads and control traffic',
            'Qualify generation and byte/sequence-checked reception before measuring FPGA',
            'Warm up MAC learning separately; identify each frame by source,run and sequence',
        ],
        'still_required': [
            'Actual switch model,physical port assignments and VLAN capability',
            'EKF CPU,NIC identity and complete upstream PCIe topology',
            'Board specimen identity,populated I2C expander and safe platform top',
            'Correct DIOT media modules and qualified SFP host-side1000BASE-X mode',
            'Independent host/NIC and external-switch qualification measurements',
        ],
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--target', type=Path, default=ROOT / 'TARGET_CONFIGURATION.json')
    p.add_argument('--connectors', nargs='+')
    p.add_argument('--trunk-gbps', default='1')
    p.add_argument('--frame-bytes', type=int, default=64)
    p.add_argument('--vlan-base', type=int, default=101)
    p.add_argument('--output', type=Path)
    a = p.parse_args()
    try:
        result = make_plan(json.loads(a.target.read_text()), a.connectors,
                           a.trunk_gbps, a.frame_bytes, a.vlan_base)
    except (ValueError, KeyError, ZeroDivisionError) as error:
        p.error(str(error))
    text = json.dumps(result, indent=2) + '\n'
    if a.output:
        a.output.write_text(text)
    else:
        print(text, end='')


if __name__ == '__main__':
    main()
