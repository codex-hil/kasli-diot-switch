#!/usr/bin/env python3
"""Derive a separately named minimum-IFG stimulus; retain prior fixtures."""
from pathlib import Path
from make_ingress_phase_sweep import render

def generate():
 s=render().replace('switch_ingress_phase_sweep_tb','switch_ingress_burst_phase_tb')
 old='for b in 1 to 25 loop wait until falling_edge(rxclk(n));end loop;'
 assert s.count(old)==1
 s=s.replace(old,'null; -- No extra pacing beyond the Ethernet IFG.')
 s=s.replace('-- Main-frame period: 1538+25 RX cycles (~79,974 fps); burst has 12-cycle IFG.', '-- Burst period:1538 RX cycles,12-cycle IFG, no extra pacing.')
 marker="wait until falling_edge(rxclk(n));rv(n)<='1';"
 assert s.count(marker)==1
 s=s.replace(marker,marker+'\n     if b=0 and not is_bg and seq<2 then\n      report "BURST_START port="&integer\'image(n)&" seq="&integer\'image(seq)&" time="&time\'image(now);\n     end if;')
 r=Path(__file__).resolve().parents[1]
 (r/'sim/switch_ingress_burst_phase_tb.vhd').write_text(s)
if __name__=='__main__':generate()
