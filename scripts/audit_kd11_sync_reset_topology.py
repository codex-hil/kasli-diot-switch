#!/usr/bin/env python3
"""Audit the measured SYNV12 reset-cell report; never grants HW admission."""
import argparse
import json
import re
from pathlib import Path


def audit(text, expected=None):
    cells = {}
    for line in text.splitlines():
        if not line.startswith('CELL '):
            continue
        match = re.fullmatch(r'CELL (.+) REF (\S+) INIT (\S+) ASYNC_REG ?(.*)', line)
        if not match:
            raise ValueError('Malformed CELL receipt')
        name, primitive, init, asynchronous = match.groups()
        if name in cells:
            raise ValueError('Duplicate cell')
        cells[name] = (primitive, init, asynchronous.lower())
    roots = {}
    for name, properties in cells.items():
        match = re.fullmatch(r'(.+)/protected_pipe_reg\[(\d+)\]', name)
        if match:
            root, index = match.groups()
            roots.setdefault(root, {})[int(index)] = properties
    if not roots:
        raise ValueError('No protected reset instances')
    if expected is not None and set(roots) != set(expected):
        raise ValueError("Reset instance inventory differs from manifest")
    consumed = set()
    instances = {}
    for root, stages in roots.items():
        if set(stages) != {0, 1}:
            raise ValueError('Protected stage inventory mismatch: ' + root)
        if any(p != 'FDPE' or i != "1'b1" or a not in {'1', 'true'}
               for p, i, a in stages.values()):
            raise ValueError('Protected primitive/INIT/ASYNC_REG mismatch: ' + root)
        hold = {}
        for name, properties in cells.items():
            match = re.fullmatch(re.escape(root) + r'/(?:with_hold[./])?hold_pipe_reg\[(\d+)\]', name)
            if match:
                hold[int(match.group(1))] = properties
                consumed.add(name)
        # KD11 sync_reset instances use default HOLD_MIN=7. A changed generic
        # needs an explicit inventory update rather than silently fewer stages.
        expected_hold = 7 if expected is None else expected[root]
        if set(hold) != set(range(expected_hold)):
            raise ValueError('Expected seven synchronous hold stages: ' + root)
        if any(p not in {'FDRE', 'FDSE'} or i != "1'b1" for p, i, _ in hold.values()):
            raise ValueError('Hold primitive/INIT mismatch: ' + root)
        consumed.update(root + '/protected_pipe_reg[' + str(i) + ']' for i in stages)
        instances[root] = {'protected_fdpe': 2, 'synchronous_hold_bits': expected_hold}
    if set(cells) != consumed:
        raise ValueError('Unclassified reset cells: ' + str(sorted(set(cells) - consumed)))
    return {'status': 'PASS_MEASURED_RESET_PRIMITIVES_NOT_TIMING_OR_CONNECTIVITY',
            'instance_count': len(instances), 'instances': instances,
            'hardware_admitted': False,
            'limits': 'Cell inventory/INIT/attributes only; input connectivity and output OR require separate audit.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report', type=Path)
    parser.add_argument('--manifest', type=Path, help='Reviewed instance-to-HOLD_MIN mapping')
    args = parser.parse_args()
    print(json.dumps(audit(args.report.read_text(), json.loads(args.manifest.read_text()) if args.manifest else None), indent=2))
