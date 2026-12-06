#!/usr/bin/env python3
"""Freeze full11+logical-CPU cyclic-FDB implementation benchmark; no HW I/O."""
import hashlib,json,shutil,subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1]
out=root/'evidence/full11-wrap-v1-2026-10-23';out.mkdir(exist_ok=False)
snapshot=out/'source_snapshot';snapshot.mkdir()
for directory,pattern in [('reference/satcat5/src/vhdl/common','*.vhd'),('reference/satcat5/src/vhdl/xilinx','7series_*.vhd'),('adapters/satcat5','*.vhd'),('rtl','*.vhd')]:
 for f in (root/directory).glob(pattern):
  dst=snapshot/f.relative_to(root);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,dst)
for f in (root/'build/full-11-macreset-v2-learning').iterdir():
 if f.suffix in ('.v','.init'):
  dst=snapshot/'build/full-11-wrap-learning'/f.name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,dst)
top=(snapshot/'build/full-11-wrap-learning/switch_top.v').read_text()
assert ".P(4'd11)" in top and ".W(5'd16)" in top and '.DEFAULT_PORT_MASK(32\'d4095)' in top
scripts=snapshot/'scripts';scripts.mkdir()
synth=(root/'scripts/synthesize_panel_counter_switch.tcl').read_text()
a=synth.index('set label ');b=synth.index('set out ',a)
synth=synth[:a]+'set label full-11-wrap-learning\n'+synth[b:]
synth=synth.replace('panel_diagnostic.v','switch_top.v').replace('synth_design -top panel_diagnostic','synth_design -top switch_top')
synth=synth.replace('report_utilization -file $out/synth_utilization.rpt', '''create_clock -name sys -period 8 [get_ports clk]
foreach p [get_ports -filter {NAME =~ refp*}] {create_clock -name $p -period 8 $p}
foreach pin [get_pins -hier -filter {REF_PIN_NAME == RXOUTCLK || REF_PIN_NAME == TXOUTCLK}] {
 create_clock -name [string map {/ _} $pin] -period 16 $pin
}
source $root/scripts/cdc_constraints.tcl
report_utilization -file $out/synth_utilization.rpt''')
(scripts/'synthesize_full11_wrap.tcl').write_text(synth)
impl=(root/'scripts/implement_full.tcl').read_text()
impl=impl.replace('set label [lindex $argv 0]','set label 11-wrap-learning')
impl=impl.replace('set gates [lsort', 'set gates [lsort',1)
needle='for {set i 0} {$i<[llength $gates]} {incr i}'
impl=impl.replace(needle,'if {[llength $gates]!=11 || [llength $qs]!=3 || [llength $ib]!=3} {error "Expected11 lanes/3 commons/3 refs"}\n'+needle,1)
impl=impl.replace('placed_route_utilization','route_utilization').replace('placed_route_timing','route_timing').replace('placed_route_drc','route_drc').replace('placed_route_clocks','clock_utilization').replace('placed_route.dcp','route.dcp')
impl=impl.replace('write_checkpoint -force route.dcp', '''source $root/scripts/check_sysclock.tcl
report_bus_skew -file bus_skew.rpt
report_cdc -details -file cdc_details.rpt
report_methodology -file methodology.rpt
report_exceptions -ignored -file ignored_exceptions.rpt
report_route_status -file route_status.rpt
write_checkpoint -force route.dcp''')
(scripts/'implement_full11_wrap.tcl').write_text(impl)
for name in ('cdc_constraints.tcl','check_sysclock.tcl'):shutil.copy2(root/'scripts'/name,scripts/name)
files={str(f.relative_to(snapshot)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(snapshot.rglob('*')) if f.is_file()}
previous=root/'evidence/full-11-macreset-v2-learning-real/source_snapshot';diffs=[]
for p,d in files.items():
 if p.startswith('scripts/'):continue
 old=previous/p.replace('full-11-wrap-learning','full-11-macreset-v2-learning')
 if not old.exists():diffs.append(dict(path=p,change='BASELINE_SOURCE_NOT_PRESENT'))
 elif hashlib.sha256(old.read_bytes()).hexdigest()!=d:diffs.append(dict(path=p,change='SOURCE_DIFFERS'))
m=dict(revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(),part='xc7a200tffg1156-3',toolchain='Vivado2025.2 on Dell,4 threads',physical_ports=11,cpu_ports=1,cpu_enabled=True,core_data_bytes=16,flood_only=False,configuration='8 DIOT+3 SFP, logicalCPU enabled, W16 core125MHz, cyclic64-entry FDB,2KiB ingress/4KiB egress',scope='Internal full subsystem benchmark; temporary CPU/Wishbone/sys/reset boundary pins lack final IO delays; no board bitstream or quad-core SoC proof',files=files,source_digest=hashlib.sha256(json.dumps(files,sort_keys=True,separators=(',',':')).encode()).hexdigest(),source_digest_method='SHA256 compact sorted JSON file-to-hash mapping',differences_from_baseline=diffs)
(out/'source_manifest.json').write_text(json.dumps(m,indent=2)+'\n')
(out/'input.sha256').write_text(''.join(d+'  source_snapshot/'+p+'\n' for p,d in files.items()))
(out/'run.sh').write_text('''#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
trap 'exit 143' TERM INT
trap 'rc=$?; printf "%s\\n" "$rc" > build.exit' EXIT
exec 9>/srv/nvme-fast-1/vivado-work/.vivado-build.lock
flock 9
date -u +%FT%TZ > build_started_utc.txt
sha256sum -c input.sha256 > input_verification.log
/usr/bin/time -v -o synth_time.txt /home/codex-hil/.local/bin/vivado -mode batch -nojournal -log synth.log -source source_snapshot/scripts/synthesize_full11_wrap.tcl > synth_stdout.log 2>&1
test -s source_snapshot/evidence/full-11-wrap-learning/synth.dcp
/usr/bin/time -v -o route_time.txt /home/codex-hil/.local/bin/vivado -mode batch -nojournal -log route.log -source source_snapshot/scripts/implement_full11_wrap.tcl > route_stdout.log 2>&1
test -s source_snapshot/evidence/full-11-wrap-learning/route.dcp
test -s source_snapshot/evidence/full-11-wrap-learning/route_timing.rpt
date -u +%FT%TZ > build_finished_utc.txt
printf "COMPLETE\\n" > build.OK
''')
print(out);print(json.dumps(diffs,indent=2))
