#!/usr/bin/env python3
"""Bind every KD11 compilation input; allow exactly the reviewed buffer parameter."""
import argparse
import hashlib
import json
from pathlib import Path

CHANGE = 'rtl/switch_system.vhd'

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def inventory(source):
    paths = (list((source/'reference/satcat5/src/vhdl/common').glob('*.vhd'))
             + list((source/'reference/satcat5/src/vhdl/xilinx').glob('7series_*.vhd'))
             + list((source/'adapters/satcat5').glob('*.vhd'))
             + list((source/'rtl').glob('*.vhd'))
             + list((source/'build/kd11-diagnostic-v1').glob('*.init'))
             + [source/'build/kd11-diagnostic-v1/kd11_diagnostic.v'])
    return {str(p.relative_to(source)): sha(p.read_bytes()) for p in paths}

def validate(baseline, candidate, baseline_switch, candidate_switch):
    if len(baseline) != 241:
        raise ValueError('Expected complete qualified 241-input baseline')
    if set(candidate) != set(baseline):
        raise ValueError('Compilation input membership changed')
    if sha(baseline_switch) != baseline[CHANGE]:
        raise ValueError('Baseline switch text/hash mismatch')
    if sha(candidate_switch) != candidate[CHANGE]:
        raise ValueError('Candidate switch text/hash mismatch')
    changed = sorted(n for n in baseline if baseline[n] != candidate[n])
    if changed != [CHANGE]:
        raise ValueError('Unexpected changed compilation inputs: '+repr(changed))
    old, new = b'OBUF_KBYTES=>4', b'OBUF_KBYTES=>16'
    if baseline_switch.count(old) != 1 or baseline_switch.replace(old, new) != candidate_switch:
        raise ValueError('Expected exactly one buffer parameter textual change')
    return dict(status='PASS_EXACT241_INPUTS_ONLY_OBUF4_TO16', inputs=241,
                changed=changed, hardware_admitted=False)

def audit(candidate, baseline_manifest, baseline_switch):
    base = json.loads(baseline_manifest.read_text())
    actual = inventory(candidate/'source')
    result = validate(base, actual, baseline_switch.read_bytes(),
                      (candidate/'source'/CHANGE).read_bytes())
    pinned = json.loads((candidate/'source-manifest.json').read_text())
    if any(pinned.get(n) != h for n,h in actual.items()):
        raise ValueError('Frozen manifest and actual inputs differ')
    result.update(baseline_manifest_sha256=sha(baseline_manifest.read_bytes()),
                  candidate_manifest_sha256=sha((candidate/'source-manifest.json').read_bytes()))
    return result

if __name__ == '__main__':
    p=argparse.ArgumentParser();p.add_argument('candidate',type=Path)
    p.add_argument('baseline_manifest',type=Path);p.add_argument('baseline_switch',type=Path)
    a=p.parse_args();print(json.dumps(audit(a.candidate,a.baseline_manifest,a.baseline_switch),indent=2))
