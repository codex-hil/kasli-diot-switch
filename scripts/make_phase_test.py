#!/usr/bin/env python3
"""Reuse directed checks with independently phase-shifted port clocks.

This is a phase-offset CDC regression, not unrelated-frequency or metastability
simulation. Physical TX is scored in its own port domain; CPU in sys.
"""
from pathlib import Path
r = Path(__file__).resolve().parents[1]
s = (r / 'sim/switch_directed_tb.vhd').read_text().replace('switch_directed_tb', 'switch_phase_tb')
s = s.replace("clocks<=(others=>clk);", "phase_clocks:for i in 0 to P-1 generate clocks(i)<=transport clk after (i+1)*300 ps;end generate;")
a = s.index(' monitor:process(clk)')
b = s.index(' stimulus:process', a)
monitor = s[a:b]
physical = monitor.split(' for portnum in 0 to P-1 loop\n', 1)[1].split(' end loop;\n if cv=', 1)[0].replace('idx(portnum)', 'idx')
cpu = " if cv=" + monitor.split(' if cv=', 1)[1].split(' end if;end if;end process;', 1)[0]
replacement = ''' physical_monitors:for portnum in 0 to P-1 generate
 monitor:process(clocks(portnum))
 variable idx:integer:=0;variable expected:std_logic_vector(7 downto 0);
 begin if rising_edge(clocks(portnum)) then
 if rst='1' then counts(portnum)<=0;idx:=0;else
''' + physical + '''
 end if;end if;end process;
 end generate;
 cpu_monitor:process(clk)
 variable ci:integer:=0;
 begin if rising_edge(clk) then
 if rst='1' then cpu_count<=0;ci:=0;else
''' + cpu + '''
 end if;end if;end process;
'''
s = s[:a] + replacement + s[b:]
(r / 'sim/switch_phase_tb.vhd').write_text(s)
