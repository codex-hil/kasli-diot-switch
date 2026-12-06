#!/usr/bin/env python3
"""Render phase sweep from the existing byte-exact background fixture."""
from pathlib import Path
from make_ingress_background_test import generate

def render():
 generate()
 r=Path(__file__).resolve().parents[1]
 s=(r/'sim/switch_ingress_background_tb.vhd').read_text()
 s=s.replace('switch_ingress_background_tb','switch_ingress_phase_sweep_tb')
 s=s.replace('FAULT_BG_DUP:boolean:=false','FAULT_BG_DUP:boolean:=false;START1_CYCLES:natural:=0;START2_CYCLES:natural:=0')
 marker='report "SCORE_BEGIN port="'
 offset='if n=1 then\n    for k in 1 to START1_CYCLES loop wait until falling_edge(rxclk(n));end loop;\n   elsif n=2 then\n    for k in 1 to START2_CYCLES loop wait until falling_edge(rxclk(n));end loop;\n   end if;\n   '
 assert s.count(marker)==1
 return s.replace(marker,offset+marker)
if __name__=='__main__':
 r=Path(__file__).resolve().parents[1]
 (r/'sim/switch_ingress_phase_sweep_tb.vhd').write_text(render())
