#!/usr/bin/env python3
"""Change upstream testbench configuration only; never switching RTL."""
from pathlib import Path
root=Path(__file__).resolve().parents[1]
s=(root/'reference/satcat5/sim/vhdl/switch_core_tb.vhd').read_text()
for n,w in [(2,4),(13,16)]:
 name=f'switch_core_{n}p_tb'
 v=s.replace('switch_core_tb',name).replace('constant PORT_COUNT : integer := 5;',f'constant PORT_COUNT : integer := {n};')
 v=v.replace('ALLOW_PRECOMMIT => true','ALLOW_PRECOMMIT => false').replace('DATAPATH_BYTES  => 4',f'DATAPATH_BYTES  => {w}').replace('OBUF_KBYTES     => 16','OBUF_KBYTES     => 4').replace('MAC_TABLE_SIZE  => PORT_COUNT','MAC_TABLE_SIZE  => 64')
 # Match benchmark's finite descriptor counts as well as byte capacities.
 v=v.replace('MAC_TABLE_SIZE  => 64)', 'IBUF_PACKETS    => 16,\n    OBUF_PACKETS    => 16,\n    MAC_TABLE_SIZE  => 64)')
 (root/'scripts'/f'{name}.vhd').write_text(v)
