#!/usr/bin/env python3
"""Freeze paired logical integration Vivado inputs. No board access."""
import argparse,hashlib,json,shutil,subprocess
from pathlib import Path
r=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--output',default='evidence/rx-spacing-logic-synth-v1-2026-10-25');args=parser.parse_args()
out=r/args.output;out.mkdir(exist_ok=False)
for group,pattern in [('rtl','*.vhd'),('adapters/satcat5','*.vhd'),('reference/satcat5/src/vhdl/common','*.vhd'),('reference/satcat5/src/vhdl/xilinx','7series_*.vhd')]:
 for f in (r/group).glob(pattern):
  p=out/'source'/f.relative_to(r);p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,p)
p=out/'source/scripts';p.mkdir();shutil.copy2(r/'scripts/cdc_constraints.tcl',p/'cdc_constraints.tcl')
for name in ('top.vhd','build.tcl'):shutil.copy2(r/'diagnostics/rx_spacing_qualification'/name,out/name)
files={str(f.relative_to(out)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(out.rglob('*')) if f.is_file()}
(out/'inputs.json').write_text(json.dumps(dict(revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=r,text=True).strip(),toolchain='Vivado2025.2,4threads',fpga='xc7a200tffg1156-3',ports=3,cpu_initially_enabled=False,datapath_bytes=8,ingress_kbytes=4,egress_kbytes=4,trace_port=0,rx_spacing_modes=[False,True],scope='Paired OOC logical switch integration only; no PCS/GTP/pinout/full-board resources or routed timing qualification',files=files),indent=2)+'\n')
print(out)
