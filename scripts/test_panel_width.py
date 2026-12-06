#!/usr/bin/env python3
"""Offline elaboration checks, including retained default RTL compatibility."""
import re,sys
from pathlib import Path
r=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(r/'gateware'))
from panel_diagnostic import PanelDiagnostic
from migen.fhdl import verilog
from migen.build.xilinx.common import xilinx_special_overrides
for width in (4,8,16):
 m=PanelDiagnostic(with_switch=True,with_counters=True,switch_width=width)
 s=verilog.convert(m,ios=m.ios(),name='panel_diagnostic',special_overrides=xilinx_special_overrides).main_source
 assert re.search(r"\.W\(\d+'d"+str(width)+r"\)",s)
 if width==4:
  assert s==(r/'build/panel3-switch-v3/panel_diagnostic.v').read_text(), 'Default generated RTL changed'
 print('PASS width',width)
try:PanelDiagnostic(switch_width=3)
except ValueError:print('PASS invalid width rejected')
else:raise AssertionError('Invalid width accepted')
