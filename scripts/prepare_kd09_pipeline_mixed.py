#!/usr/bin/env python3
from pathlib import Path
import sys
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'gateware'))
from migen.fhdl import verilog
from panel_rx_spacing_pipeline import PanelRxSpacingPipeline
m=PanelRxSpacingPipeline(timeout=1200,divisor=4,port_index=0);p=m.collector;ios=set()
for name in ('start','busy','links','tx','packet_done'):
 s=getattr(m,name);s.name_override=name;ios.add(s)
for name in ('valid','completed','error','error_source','data','generations','trace_valid','trace_error','trace_first','trace_used','trace_total','trace_next','trace_data','spacing_valid','spacing_errors','spacing_generations','spacing_data','cyc','stb','we','adr','dat_w','sel','dat_r','ack','err'):
 s=getattr(p,name);s.name_override=name;ios.add(s)
out=r/'build/kd09-pipeline-mixed';out.mkdir(parents=True,exist_ok=True)
(out/'pipeline.v').write_text(verilog.convert(m,ios=ios,name='kd09_pipeline').main_source)
