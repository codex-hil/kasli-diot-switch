#!/usr/bin/env python3
"""Freeze explicit KD09 single combined-pressure/recovery deployment; offline, no device access.

Requires successful prior KD09 programming/smoke under shared station/board leases.
No bitstream or programming command in this bundle. Run only on the owning EKF
with both local leases and remote board lease retained throughout test/cleanup.
"""
import argparse,ast,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
NATIVE={'afxdp_rx_probe':'8587f347ced96fee1416e42578a4980674c201b9f6df7331b1bb77e7aa8633b6','afxdp_rx_two_source':'05309789e8703572479ab36a2727a197b6e58adb52cd5e5fe6a26acb5edf3dee'}
def prepare(output):
 old=ROOT/'evidence/kd08-first-reject-v1-2026-10-25/deploy'
 for n,h in NATIVE.items():
  if hashlib.sha256((old/n).read_bytes()).hexdigest()!=h:raise ValueError('Native binary pin mismatch')
 runner=(ROOT/'scripts/kd09_recovery_runner.py').read_text();ast.parse(runner)
 out=Path(output);out.mkdir(exist_ok=False);d=out/'deploy';d.mkdir()
 for n in NATIVE:shutil.copy2(old/n,d/n)
 shutil.copytree(old/'lib',d/'lib')
 scripts=d/'scripts';scripts.mkdir()
 for f in (ROOT/'scripts').glob('*.py'):shutil.copy2(f,scripts/f.name)
 (d/'run.py').write_text(runner)
 files={str(f.relative_to(d)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(d.rglob('*')) if f.is_file()}
 (d/'hashes.txt').write_text(''.join(h+'  '+n+'\n' for n,h in files.items()))
 manifest=dict(status='PREPARED_NOT_DEPLOYED',uart_version=9,profile='fanin-overload-100',offered_frames=200,repetitions=1,history_capture_seconds=10,native_deadline_seconds=20,capture_reserve_ns=300000000,bounded_overflow_conservation_required=True,complete_first_reject_history_required=True,attached_recovery_required=True,calibration_frames_in_pressure_rx=2,recovery_frames_after_pressure_snapshot=2,software_ack_guard_seconds=9,probe_budget_ns=750000000,recovery_capture_seconds=3,recovery_capture_timeout_seconds=4,background_limit=16,fpga_programming=False,requires='Prior qualified KD09 smoke; sorted local EKF+DIOT leases and remote inherited FD0 lease, all held through cleanup. Exit3 retains leases.',scope='Both native overload accounting and pre-ACK two-frame recovery required; calibration included in unchanged background16; recovery excluded from pressure final snapshot; not sustained/wire-rate or physical wire-timing signoff',files=files)
 (out/'bundle.json').write_text(json.dumps(manifest,indent=2)+'\n');return manifest
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args();prepare(a.output);print(a.output)
