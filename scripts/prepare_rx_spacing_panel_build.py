#!/usr/bin/env python3
"""Freeze optional KD09 full3-SFP synthesis/route inputs. No hardware/bitstream."""
import argparse,hashlib,json,shutil,subprocess
from pathlib import Path
r=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--output',default='evidence/panel3-kd09-rxspacing-v1-2026-10-25')
a=p.parse_args();out=r/a.output;out.mkdir(exist_ok=False);snapshot=out/'source_snapshot'
label='panel3-switch-kd09-rxspacing-p0-ib4-w8'
for directory,pattern in [('reference/satcat5/src/vhdl/common','*.vhd'),('reference/satcat5/src/vhdl/xilinx','7series_*.vhd'),('adapters/satcat5','*.vhd'),('rtl','*.vhd'),('gateware','*.py')]:
 for f in (r/directory).glob(pattern):
  dst=snapshot/f.relative_to(r);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,dst)
for f in (r/'build/panel3-switch-trace-v1-p0-kd09-rxspacing-w8-ib4').iterdir():
 if f.suffix in ('.v','.init'):
  dst=snapshot/'build'/label/f.name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,dst)
for name in ('synthesize_panel_counter_switch.tcl','implement_panel_counter_switch.tcl'):
 text=(r/'scripts'/name).read_text().replace('set label panel3-switch-v3','set label '+label).replace('^panel3-switch-v3(-w(8|16))?$','^'+label+'$')
 dst=snapshot/'scripts'/name;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_text(text)
for f in [r/'scripts/cdc_constraints.tcl',r/'requirements-gateware.lock.txt',r/'reference/liteeth/liteeth/phy/serial/basex/pcs.py',Path(__file__)]:
 dst=snapshot/f.relative_to(r);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,dst)
files={str(f.relative_to(snapshot)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(snapshot.rglob('*')) if f.is_file()}
manifest={'revision':subprocess.check_output(['git','rev-parse','HEAD'],cwd=r,text=True).strip(),'part':'xc7a200tffg1156-3','FPGA':'xc7a200tffg1156-3','toolchain':'Dell Vivado2025.2,4threads','physical_ports':3,'logical_cpu_ports':1,'cpu_enabled':False,'datapath_bytes':8,'ingress_kbytes':4,'egress_kbytes':4,'uart_version':9,'uart_packet_bytes':1371,'trace_port':0,'rx_spacing_banks':3,'rx_spacing_words_per_bank':12,'rx_spacing_observation':'RX recovered-domain reset OR existing SYS RX-init request OR global startup reset; passive request/domain observations, not reset completion','scope':'Whole3SFP PCS/GTP/core/telemetry candidate, not full11/quadSoC; no bitstream/hardware qualification','files':files,'source_digest':hashlib.sha256(json.dumps(files,sort_keys=True,separators=(',',':')).encode()).hexdigest()}
(out/'source_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
(out/'input.sha256').write_text(''.join(d+'  source_snapshot/'+name+'\n' for name,d in files.items()))
(out/'run.sh').write_text('''#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
trap 'rc=$?; printf "%s\\n" "$rc" > build.exit' EXIT
exec 9>/srv/nvme-fast-1/vivado-work/.vivado-build.lock
flock 9
date -u +%FT%TZ > build_started_utc.txt
sha256sum -c input.sha256 > input_verification.log
/usr/bin/time -v -o synth_time.txt /home/codex-hil/.local/bin/vivado -mode batch -nojournal -log synth.log -source source_snapshot/scripts/synthesize_panel_counter_switch.tcl
test -s source_snapshot/evidence/LABEL/synth.dcp
printf 'SYNTH_COMPLETE\\n' > synth.OK
/usr/bin/time -v -o route_time.txt /home/codex-hil/.local/bin/vivado -mode batch -nojournal -log route.log -source source_snapshot/scripts/implement_panel_counter_switch.tcl
test -s source_snapshot/evidence/LABEL/route.dcp
date -u +%FT%TZ > build_finished_utc.txt
printf 'COMPLETE\\n' > build.OK
'''.replace('LABEL',label))
print(out)
