"""Offline-only candidate. No hardware runner or admission authorization.

Keep legacy executable profiles unchanged until V2 traffic coupling qualifies.
"""
import hashlib
import json
from pathlib import Path

PINS = {
    'traffic': ('5f536787a7843aee6799479233f4df19ea5a15fec6a2a47919eb401209320b37',
                '40ea44973748c1368fb16b96098fb02a6b68dafd94c5c605fda3e7b0a6654e36'),
    'fixture': ('056af7376cac5d17b1d10e9f749eaf85a0829850db4c12354437152d7bd22068',
                '09259f3666e5555c9c1dfcc25a44affa9272157b81eee8d16cc50e25a0905550'),
}


def review(directory, kind):
    """Verify immutable audit plus every archived raw result before design use."""
    root = Path(directory).resolve()
    pins = PINS[kind]
    for name, expected in zip(('audit.json', 'result_hashes.json'), pins):
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != expected:
            raise ValueError('Prerequisite pin mismatch')
    hashes = json.loads((root / 'result_hashes.json').read_text())
    if not isinstance(hashes, dict) or not hashes:
        raise ValueError('Raw manifest required')
    result_root = (root / 'results').resolve()
    for name, expected in hashes.items():
        path = result_root / name
        if path.is_symlink() or not path.resolve().is_relative_to(result_root):
            raise ValueError('Raw evidence must stay within results')
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError('Changed raw prerequisite')
    audit = json.loads((root / 'audit.json').read_text())
    if audit['leases_released'] is not True or audit['exact_runtime_restored'] is not False:
        raise ValueError('Prerequisite cleanup scope mismatch')
    if kind == 'traffic':
        if (audit['status'] != 'REPLAYED_100K_TRAFFIC_PASS_WHOLE_TRIAL_FAIL_RESTORATION'
                or audit['transaction_status'] != 'FAIL_RESTORATION'
                or audit['trial']['count'] != 100000
                or audit['trial']['unattributed_ingress'] != 0
                or audit['rx_delta'] != [0, 0, 100000]
                or audit['tx_delta'] != [0, 0, 0]
                or audit['additional_readonly_cleanup_review'] !=
                'READ_ONLY_CLEANUP_CONFIGURATION_AND_PREEXISTING_PROFILE_BYTES_VERIFIED'):
            raise ValueError('Reviewed traffic prerequisite missing')
    elif audit['status'] != 'PASS_REPLAYED_V2_QUIET_AND_CONFIGURED_PROFILE_RESTORATION':
        raise ValueError('V2 fixture prerequisite missing')
    return {'kind': kind, 'audit_sha256': pins[0], 'raw_manifest_sha256': pins[1],
            'historical_status': audit['status']}


def candidate(traffic, fixture):
    prerequisites = [review(traffic, 'traffic'), review(fixture, 'fixture')]
    return dict(status='OFFLINE_DESIGN_ONLY_NOT_HW_ADMITTED', count=100000,
                size=1514, requested_pps=80000, nominal_offered_ns=1250000000,
                theoretical_wire_occupancy_bps=(1514 + 4 + 8 + 12) * 8 * 80000,
                calibration_frames=1000, source_proof_frames=1000,
                native_receive_ms=20000, native_ack_ms=10000,
                software_ack_guard_ns=9000000000,
                minimum_receive_budget_ns=8550000000, background_bound=16,
                max_attempts=1, prerequisites=prerequisites,
                next_gate='V2 traffic transaction rollback and executor qualification',
                measured_wire_rate=False, exact_runtime_restored=False)
