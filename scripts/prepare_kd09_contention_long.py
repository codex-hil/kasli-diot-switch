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
 from kd09_contention_long_stage import prerequisite
 first=ROOT/'evidence/kd09-contention-hardware-v2-2026-10-31'
 prerequisites=prerequisite(first)
 old=ROOT/'evidence/kd08-first-reject-v1-2026-10-25/deploy'
 for n,h in NATIVE.items():
  if hashlib.sha256((old/n).read_bytes()).hexdigest()!=h:raise ValueError('Native binary pin mismatch')
 runner=(ROOT/'scripts/kd09_contention_long_runner.py').read_text();ast.parse(runner)
 out=Path(output);out.mkdir(exist_ok=False);d=out/'deploy';d.mkdir()
 for n in NATIVE:shutil.copy2(old/n,d/n)
 candidate=ROOT/'evidence/kd09-contention-long-native-v1-2026-11-04/afxdp_rx_contention_long'
 from kd09_contention_long_backend import NATIVE_SHA as CONTENTION_SHA
 if hashlib.sha256(candidate.read_bytes()).hexdigest()!=CONTENTION_SHA:raise ValueError('Contention native pin mismatch')
 shutil.copy2(candidate,d/'afxdp_rx_contention_long')
 shutil.copytree(old/'lib',d/'lib')
 scripts=d/'scripts';scripts.mkdir()
 for f in (ROOT/'scripts').glob('*.py'):shutil.copy2(f,scripts/f.name)
 (d/'run.py').write_text(runner)
 shutil.copytree(first/'results',d/'first-stage/results')
 for n in ('audit.json','result_hashes.json'):shutil.copy2(first/n,d/'first-stage'/n)
 files={str(f.relative_to(d)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(d.rglob('*')) if f.is_file()}
 (d/'hashes.txt').write_text(''.join(h+'  '+n+'\n' for n,h in files.items()))
 manifest=dict(status='PREPARED_NOT_DEPLOYED',generator_parser_version=2,uart_version=9,profile='kd09-contention-2x800k-1514b-80k-10s-v1',requested_pps=80000,size_without_fcs=1514,nominal_offered_ns=10000000000,native_receive_ms=35000,prerequisites=prerequisites,repetitions=1,generated_test_frames=1604002,trial_frames=1600000,calibration_frames=2000,proof_frames=2000,recovery_frames=2,background_limit=16,fpga_programming=False,requires='Freshreviewed30/70baselines,actualpreservedSSH_CONNECTION,sortedlocalEKF+DIOT andremotecanonicalFD0leases throughrestoration. Exit3retainsleases.',scope='ONEreversiblededicatedNICquiesce/20squietobserve/strictdouble-V2-catalog-configuration-restoration; dynamicNMstatechangesreported; closed2x800k10scontentionstage only, pinnedshortcontentionphysicalPASS, no retry-until-pass. Existingexactstateguardsunchanged; exactruntimeNOTclaimed.',files=files)
 (out/'bundle.json').write_text(json.dumps(manifest,indent=2)+'\n');return manifest
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args();prepare(a.output);print(a.output)
