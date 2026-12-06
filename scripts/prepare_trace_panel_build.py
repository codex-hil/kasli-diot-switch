#!/usr/bin/env python3
"""Freeze a three-SFP offline Vivado build; never accesses hardware."""
import argparse,hashlib,json,shutil,subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output',default='evidence/panel3-switch-trace-p0-ib4-v1-2026-10-25')
args=parser.parse_args()
out=root/args.output
out.mkdir(exist_ok=False)
snapshot=out/'source_snapshot';snapshot.mkdir()
for directory,pattern in [('reference/satcat5/src/vhdl/common','*.vhd'),('reference/satcat5/src/vhdl/xilinx','7series_*.vhd'),('adapters/satcat5','*.vhd'),('rtl','*.vhd')]:
 for f in (root/directory).glob(pattern):
  dst=snapshot/f.relative_to(root);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,dst)
for f in (root/'build/panel3-switch-trace-v1-p0-w8-ib4').iterdir():
 if f.suffix in ('.v','.init'):
  dst=snapshot/'build/panel3-switch-trace-p0-ib4-w8'/f.name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,dst)
for name in ('synthesize_panel_counter_switch.tcl','implement_panel_counter_switch.tcl'):
 text=(root/'scripts'/name).read_text().replace('set label panel3-switch-v3','set label panel3-switch-trace-p0-ib4-w8').replace('^panel3-switch-v3(-w(8|16))?$','^panel3-switch-trace-p0-ib4-w8$')
 dst=snapshot/'scripts'/name;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_text(text)
shutil.copy2(root/'scripts/cdc_constraints.tcl',snapshot/'scripts/cdc_constraints.tcl')
for f in [*sorted((root/'gateware').glob('*.py')),root/'requirements-gateware.lock.txt',root/'reference/liteeth/liteeth/phy/serial/basex/pcs.py']:
 if f.is_file():
  dst=snapshot/f.relative_to(root);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,dst)
files={str(f.relative_to(snapshot)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(snapshot.rglob('*')) if f.is_file()}
previous=root/'evidence/panel3-switch-progress-ib4-v1-2026-10-24/source_snapshot'
diffs=[]
for path,digest in files.items():
 if path.startswith('scripts/'):continue
 old=previous/path.replace('panel3-switch-trace-p0-ib4-w8','panel3-switch-progress-ib4-w8')
 if not old.exists():diffs.append(dict(path=path,change='BASELINE_SOURCE_NOT_PRESENT'))
 elif hashlib.sha256(old.read_bytes()).hexdigest()!=digest:diffs.append(dict(path=path,change='SOURCE_DIFFERS'))
manifest=dict(revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(),FPGA='xc7a200tffg1156-3',part='xc7a200tffg1156-3',physical_ports=3,cpu_ports=1,cpu_enabled=False,datapath_bytes=8,uart_version=8,trace_port=0,trace_rows=64,trace_row_bits=256,trace_rows_per_packet=8,trace_csr_device=8,tx_progress_banks=3,tx_progress_words_per_bank=8,tx_overflow_counters=4,tx_reject_counters=12,tx_metadata_words=4,rx_counters_per_bank=8,metadata_words_per_bank=1,ingress_kbytes=4,egress_kbytes=4,source_digest=hashlib.sha256(json.dumps(files,sort_keys=True,separators=(',',':')).encode()).hexdigest(),source_digest_method='SHA256 compact sorted JSON file-to-hash mapping',configuration='3 physical 1000BASE-X + disabled CPU, W8 125MHz,4KiB ingress/4KiB egress, cyclic64-entry FDB, optional8-counter RX diagnostics plus coherent64bit first-fault metadata plus four TX overflow and12 reject-cause lifetime counters plus4first-state words and3x8-word TX progress banks plus selectedport0 64x256bit firstrejecttrace/DEV8/session64/104bitrequest+448bitresponse mailboxes/8rows per KD08 packet; observed reset_rise_edges count TX-domain PCS.restart requests, not measured PMA reset',toolchain='Vivado2025.2 on Dell,4 threads',scope='Whole three-panel-port subsystem including PCS/GTP/telemetry; not full11 or quad-RISC-V integration',files=files,differences_from_loaded_panel_snapshot=diffs)
(out/'source_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
(out/'run.sh').write_text('''#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
trap 'exit 143' TERM INT
trap 'rc=$?; printf "%s\\n" "$rc" > build.exit' EXIT
exec 9>/srv/nvme-fast-1/vivado-work/.vivado-build.lock
flock 9
date -u +%FT%TZ > build_started_utc.txt
sha256sum -c input.sha256 > input_verification.log
/usr/bin/time -v -o synth_time.txt /home/codex-hil/.local/bin/vivado -mode batch -nojournal -log synth.log -source source_snapshot/scripts/synthesize_panel_counter_switch.tcl
test -s source_snapshot/evidence/panel3-switch-trace-p0-ib4-w8/synth.dcp
/usr/bin/time -v -o route_time.txt /home/codex-hil/.local/bin/vivado -mode batch -nojournal -log route.log -source source_snapshot/scripts/implement_panel_counter_switch.tcl
test -s source_snapshot/evidence/panel3-switch-trace-p0-ib4-w8/route.dcp
test -s source_snapshot/evidence/panel3-switch-trace-p0-ib4-w8/route_timing.rpt
date -u +%FT%TZ > build_finished_utc.txt
printf "COMPLETE\\n" > build.OK
''')
(out/'input.sha256').write_text(''.join(d+'  source_snapshot/'+p+'\n' for p,d in files.items()))
print(out)
print(json.dumps(diffs,indent=2))
