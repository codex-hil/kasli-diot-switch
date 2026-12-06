#!/usr/bin/env python3
"""Export the actual opt-in poller/UART with explicit test-only I/O names."""
from pathlib import Path
import sys
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'gateware'))
from migen import Module,Constant
from migen.fhdl import verilog
from panel_counter_poller import PanelCounterPoller
from panel_counter_telemetry import PanelCounterTelemetry
m=Module();m.submodules.poller=p=PanelCounterPoller(timeout=1200,counter_count=9)
m.submodules.uart=u=PanelCounterTelemetry(divisor=4,counter_count=9)
m.comb += [u.start.eq(p.completed),u.links.eq(7),u.valid.eq(p.valid),u.error.eq(p.error),u.data.eq(p.data),u.generations.eq(p.generations)]
ios=set()
for name in ('start','busy','valid','completed','error','data','generations','cyc','stb','we','adr','dat_w','sel','dat_r','ack','err'):
 s=getattr(p,name);s.name_override=name;ios.add(s)
for name,s in [('uart_tx',u.tx),('uart_busy',u.busy),('uart_done',u.done)]:s.name_override=name;ios.add(s)
out=r/'build/kd04-mixed';out.mkdir(parents=True,exist_ok=True)
v=verilog.convert(m,ios=ios,name='kd04_pipeline');(out/'kd04_pipeline.v').write_text(v.main_source)
print(out/'kd04_pipeline.v')
