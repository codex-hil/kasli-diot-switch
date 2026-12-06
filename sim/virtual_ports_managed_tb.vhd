-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.env.all;
entity virtual_ports_managed_tb is end;
architecture tb of virtual_ports_managed_tb is
 signal clk:std_logic:='0';signal reset:std_logic:='1';
 signal lc,cv,cr,sr,sb,sv,sc,rv,re:std_logic_vector(7 downto 0):=(others=>'0');
 signal cmd:std_logic_vector(2047 downto 0):=(others=>'0');signal gen:std_logic_vector(255 downto 0);
 signal snap:std_logic_vector(17919 downto 0);signal data:std_logic_vector(63 downto 0);
 function config(op,p:natural) return std_logic_vector is
 variable x:std_logic_vector(255 downto 0):=(others=>'0');
 begin
  x(7 downto 0):=std_logic_vector(to_unsigned(op,8));
  if op=1 or op=3 then
   x(39 downto 8):=std_logic_vector(to_unsigned(100+p,32));x(71 downto 40):=std_logic_vector(to_unsigned(p+2,32));
   x(103 downto 72):=x"00000054";x(151 downto 136):=x"003C";
   x(199 downto 152):=x"025650000001";x(200+p):='1';
  end if;return x;
 end;
begin
 clk<=not clk after 4 ns;
 lanes:for p in 0 to 7 generate lc(p)<=not lc(p) after (4+p)*1 ns;end generate;
 dut:entity work.virtual_ports_managed port map(clk,reset,lc,cmd,cv,cr,sr,sb,sv,sc,gen,snap,data,rv,re,data,rv,x"FF");
 process
  procedure tick is begin wait until rising_edge(clk);wait for 1 ns;end;
  procedure send(op:natural) is begin
   loop tick;exit when cr=x"FF";end loop;
   wait until falling_edge(clk);
   for p in 0 to 7 loop cmd(256*p+255 downto 256*p)<=config(op,p);end loop;
   cv<=x"FF";tick;cv<=x"00";
   -- Readiness returns only after destination valid/ready acceptance.
   loop tick;exit when cr=x"FF";end loop;
  end;
  procedure capture is begin
   loop tick;exit when sb=x"00";end loop;
   sr<=x"FF";tick;sr<=x"00";
   loop tick;exit when sb=x"00" and sv=x"FF";end loop;
  end;
 begin
  tick;tick;reset<='0';for i in 0 to 8 loop tick;end loop;
  capture;
  for p in 0 to 7 loop assert unsigned(snap(2240*p+2179 downto 2240*p+2176))=0 report "boot not OFF" severity failure;end loop;
  send(3);send(1);wait for 30 us;send(4);wait for 1 us;capture;
  for p in 0 to 7 loop
   assert unsigned(snap(2240*p+63 downto 2240*p))=p+2 report "sent" severity failure;
   assert unsigned(snap(2240*p+255 downto 2240*p+192))=p+2 report "good" severity failure;
   assert snap(2240*p+2179 downto 2240*p+2176)="1000" report "completion flags" severity failure;
   assert unsigned(snap(2240*p+2111 downto 2240*p+2048))=3 and unsigned(snap(2240*p+2175 downto 2240*p+2112))=0 report "commands" severity failure;
   assert unsigned(snap(2240*p+2047 downto 2240*p+2016))=100+p report "run identity" severity failure;
   assert unsigned(gen(32*p+31 downto 32*p))=2 report "snapshot generation" severity failure;
  end loop;
  reset<='1';wait for 2 ns;assert sv=x"00" report "stale snapshot after reset" severity failure;
  tick;reset<='0';for i in 0 to 8 loop tick;end loop;capture;
  for p in 0 to 7 loop assert unsigned(snap(2240*p+2179 downto 2240*p))=0 report "reset retained traffic or counters" severity failure;end loop;
  report "PASS managed eight endpoints: SYS commands, distinct lane clocks, coherent snapshots, exact runs/counts, shared reset OFF" severity note;
  std.env.stop;wait;
 end process;
 process begin wait for 200 us;assert false report "managed timeout" severity failure;end process;
end architecture;
