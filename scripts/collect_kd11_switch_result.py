#!/usr/bin/env python3
"""Strict collector for frozen KD11 switch simulation runs; no hardware access."""
import argparse
import hashlib
import json
from pathlib import Path

def collect(root, sfp=False, ingress=False, matrix=False, stalls=False, fdb=False):
    ingress = ingress or matrix
    log = (root / 'dell-run.txt').read_text()
    code = int((root / 'exit.txt').read_text().strip())
    top = 'kd11_switch_fdb_tb' if fdb else 'kd11_switch_stall_tb' if stalls else 'kd11_switch_ingress_tb' if ingress else 'kd11_switch_system_tb'
    required = ['All tests completed.', 'PASS ' + top + ': all assertions reached completion']
    if sfp:
        required.append('PASS three raw SFP outputs: nine byte-exact frames with independent Python FCS')
    if ingress:
        required.append('PASS raw SFP ingress: eight virtual destinations, six byte-exact SFP egress frames, no reflection')
    if matrix:
        required.extend(['PASS raw SFP ingress index ' + str(i) for i in range(3)])
        required.append('PASS ALL THREE RAW SFP INGRESS CASES')
    if stalls:
        required.append('PASS stalled raw SFP outputs: nine byte-exact frames, stable valid/data, actual stalls on every port')
    if fdb:
        required.append('PASS learned FDB unicast: source8 warmup, three exact frames only on SFP0, no virtual or other-SFP leakage')
    errors = [token for token in ['assertion failure', 'ghdl:error:', 'Traceback (most recent call last)', ':error:'] if token in log]
    missing = [marker for marker in required if marker not in log]
    return dict(status='PASS_SIMULATION_ONLY' if code == 0 and not errors and not missing else 'FAIL',
                exit_code=code, missing_markers=missing, errors=errors, raw_sfp_checked=sfp,
                hardware_access=False, raw_sfp_ingress_checked=ingress, log_sha256=hashlib.sha256(log.encode()).hexdigest())

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('directory', type=Path)
    p.add_argument('--sfp', action='store_true')
    p.add_argument('--ingress', action='store_true')
    p.add_argument('--matrix', action='store_true')
    p.add_argument('--stalls', action='store_true')
    p.add_argument('--fdb', action='store_true')
    a = p.parse_args()
    result = collect(a.directory, a.sfp, a.ingress, a.matrix, a.stalls, a.fdb)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['status'] == 'PASS_SIMULATION_ONLY' else 1)
