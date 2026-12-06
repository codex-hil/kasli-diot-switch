#!/usr/bin/env python3
"""Freeze explicit KD09 disconnected-quiesce-observe-restore deployment; offline, no device access.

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
 runner=(ROOT/'scripts/kd09_stability_runner.py').read_text();ast.parse(runner)
 out=Path(output);out.mkdir(exist_ok=False);d=out/'deploy';d.mkdir()
 for n in NATIVE:shutil.copy2(old/n,d/n)
 shutil.copytree(old/'lib',d/'lib')
 scripts=d/'scripts';scripts.mkdir()
 for f in (ROOT/'scripts').glob('*.py'):shutil.copy2(f,scripts/f.name)
 (d/'run.py').write_text(runner)
 files={str(f.relative_to(d)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(d.rglob('*')) if f.is_file()}
 (d/'hashes.txt').write_text(''.join(h+'  '+n+'\n' for n,h in files.items()))
 manifest=dict(status='PREPARED_NOT_DEPLOYED',uart_version=9,profile='readonly-three-sample-stability',samples=3,minimum_spacing_ns=5000000000,command_budget_seconds=90,repetitions=1,generated_test_frames=0,configuration_changes=False,fpga_programming=False,requires='SortedlocalEKF+DIOT/remotecanonicalFD0leases andactualpreservedSSH_CONNECTION, freshidentity.',scope='Finiteobservationonly, nocandidateautoselection/mutation/loadretry/5sstage.',files=files)
 (out/'bundle.json').write_text(json.dumps(manifest,indent=2)+'\n');return manifest
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args();prepare(a.output);print(a.output)
