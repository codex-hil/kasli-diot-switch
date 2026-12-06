#!/usr/bin/env python3
from pathlib import Path
import sys
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'gateware'))
from migen.fhdl import verilog
from panel_tx_overflow_poller import PanelTxOverflowPoller
m=PanelTxOverflowPoller(timeout=600);ios=set()
for name in ('start','busy','valid','completed','error','data','generation','cyc','stb','we','adr','dat_w','sel','dat_r','ack','err'):
 s=getattr(m,name);s.name_override=name;ios.add(s)
out=r/'build/tx-poller-mixed';out.mkdir(parents=True,exist_ok=True)
(out/'tx_poller.v').write_text(verilog.convert(m,ios=ios,name='panel_tx_overflow_poller').main_source)
print(out/'tx_poller.v')
