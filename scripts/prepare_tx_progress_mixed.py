#!/usr/bin/env python3
import sys
from pathlib import Path
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'gateware'))
from migen.fhdl import verilog
from panel_tx_progress_poller import PanelTxProgressPoller
m=PanelTxProgressPoller(timeout=500,port_index=2);ios=set()
for name in ('start','busy','valid','completed','error','data','generation','cyc','stb','we','adr','dat_w','sel','dat_r','ack','err'):
 s=getattr(m,name);s.name_override=name;ios.add(s)
out=r/'build/tx-progress-mixed';out.mkdir(parents=True,exist_ok=True)
(out/'poller.v').write_text(verilog.convert(m,ios=ios,name='panel_tx_progress_poller').main_source)
