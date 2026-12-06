#!/usr/bin/env python3
"""Freeze KD09 finite SRAM smoke with KD08 rollback; no device/network access."""
import argparse,ast,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CANDIDATE='cad0cdcde78cb3d90dbe38385e77d5292b7d4d2ef2f65716a334337a687fcb8a'
GOLDEN='6dab60b96b596ded105d53d27d06d7b0429e69ef93354c4c78b5751bfb1d273e'
def prepare(output):
 bits=[('candidate.bit',ROOT/'evidence/panel3-kd09-bitstream-v1-2026-10-26/output/panel3-kd09-rxspacing.bit',CANDIDATE),('golden.bit',ROOT/'evidence/panel3-switch-trace-p0-ib4-v2-2026-10-25/bitstream-kd08-v2/panel3-switch-trace-p0-ib4.bit',GOLDEN)]
 for _,src,h in bits:
  if hashlib.sha256(src.read_bytes()).hexdigest()!=h:raise ValueError('Bitstream pin mismatch')
 out=Path(output);out.mkdir(exist_ok=False);d=out/'deploy';d.mkdir()
 old=ROOT/'evidence/panel3-kd08-smoke-v2-2026-10-25/deploy'
 for n in ('ekf_panel_jtag.cfg','panel_frame_test.py'):shutil.copy2(old/n,d/n)
 for f in (ROOT/'scripts').glob('*.py'):shutil.copy2(f,d/f.name)
 runner=(ROOT/'scripts/kd09_smoke_runner.py').read_text();ast.parse(runner);(d/'remote_main.py').write_text(runner)
 for n,src,h in bits:shutil.copy2(src,d/n)
 files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(d.iterdir()) if p.is_file()}
 (d/'hashes.txt').write_text(''.join(h+'  '+n+'\n' for n,h in files.items()))
 manifest=dict(status='PREPARED_NOT_DEPLOYED',files=files,candidate_version=9,baseline_and_rollback_version=8,scope='24finiteforwardingcases+passiveRXobservations; not sustained/load/fanin/physicalwiretiming signoff',requires='Sorted local EKF+DIOT leases and remoteFD9(canonicalstdinFD0) throughoutprogram/UART/Ethernet/rollback; exit3 retainleases',programming='Volatile SRAM only; bounded112sish bitfile-size dependent timeout; no flash/controller/Si/OTP writes')
 (out/'bundle.json').write_text(json.dumps(manifest,indent=2)+'\n');return manifest
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args();prepare(a.output);print(a.output)
