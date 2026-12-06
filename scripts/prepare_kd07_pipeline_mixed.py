#!/usr/bin/env python3
from pathlib import Path
import sys
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'gateware'))
from migen.fhdl import verilog
from panel_progress_pipeline import PanelProgressPipeline
m=PanelProgressPipeline(timeout=1200,divisor=4);p=m.collector;ios=set()
for name in ('start','busy','links','tx','packet_done'):
 s=getattr(m,name);s.name_override=name;ios.add(s)
for name in ('valid','completed','error','error_source','data','generations','cyc','stb','we','adr','dat_w','sel','dat_r','ack','err'):
 s=getattr(p,name);s.name_override=name;ios.add(s)
out=r/'build/kd07-pipeline-mixed';out.mkdir(parents=True,exist_ok=True)
(out/'pipeline.v').write_text(verilog.convert(m,ios=ios,name='kd07_pipeline').main_source)
