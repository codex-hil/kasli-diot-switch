"""Freeze one bounded KD11 SRAM trial, exact KD09 recovery and Python dependencies; offline."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
IMAGES = {
    'candidate.bit': ('evidence/kd11-shared-admin-bitstream-v1-20261125/reports/kd11-shared-admin.bit',
                      'dd5d68e0dca255cc7ab1872a0cf413e5d1266c435d2112c3cf64caa8c9a65801'),
    'golden.bit': ('evidence/panel3-kd09-bitstream-v1-2026-10-26/output/panel3-kd09-rxspacing.bit',
                   'cad0cdcde78cb3d90dbe38385e77d5292b7d4d2ef2f65716a334337a687fcb8a'),
}


def prepare(output):
    assert json.loads((ROOT/'evidence/kd11-shared-admin-qualification-v1-20261125/cdc-qualification.json').read_text())['status'] == 'PASS_REVIEWED_DIGITAL_CDC_DIAGNOSTIC_NOT_PHYSICAL_OR_MTBF'
    for source, digest in IMAGES.values():
        assert hashlib.sha256((ROOT/source).read_bytes()).hexdigest() == digest
    output.mkdir(exist_ok=False)
    pending = ['kd11_physical_runner', 'wait_panel_ready', 'capture_panel_counters']
    copied = set()
    while pending:
        module = pending.pop()
        if module in copied:
            continue
        source = ROOT/'scripts'/f'{module}.py'
        tree = ast.parse(source.read_text())
        copied.add(module)
        shutil.copy2(source, output/source.name)
        for node in ast.walk(tree):
            names = [node.module] if isinstance(node, ast.ImportFrom) else (
                [alias.name for alias in node.names] if isinstance(node, ast.Import) else [])
            for name in names:
                if name and (ROOT/'scripts'/f'{name}.py').exists():
                    pending.append(name)
    shutil.copy2(ROOT/'evidence/panel3-kd09-smoke-v1-2026-10-26/deploy/ekf_panel_jtag.cfg', output/'ekf_panel_jtag.cfg')
    for name, (source, digest) in IMAGES.items():
        shutil.copy2(ROOT/source, output/name)
    manifest = dict(status='PREPARED_OFFLINE_NOT_EXECUTED', files={
        path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(output.iterdir())
    }, scope='One finite8generator/8analyzer/72NIC-data-frame/24reply trial; always restore KD09',
        privilege='Root for AF_PACKET; full local EKF+DIOT+NIC and remote DIOT leases required',
        failure='No identical retry; failed recovery retains remote and local leases for operator',
        mutation='At most baseline KD09, candidate KD11 and recovery KD09 volatile SRAM loads; no flash/Si/network configuration')
    (output/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    prepare(args.output)
    print(args.output)
