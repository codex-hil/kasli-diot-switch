-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
-- Source-domain event bank. No CDC or software interface is implied here.
entity event_counters is
 generic(COUNT:positive:=4; WIDTH:positive:=64);
 port(clk,reset_p:in std_logic;
      events:in std_logic_vector(COUNT-1 downto 0);
      capture:in std_logic;
      snapshot:out std_logic_vector(COUNT*WIDTH-1 downto 0);
      live:out std_logic_vector(COUNT*WIDTH-1 downto 0));
end;
architecture rtl of event_counters is
 type counts_t is array(0 to COUNT-1) of unsigned(WIDTH-1 downto 0);
 signal totals:counts_t:=(others=>(others=>'0'));
begin
 live_words:for n in 0 to COUNT-1 generate
  live((n+1)*WIDTH-1 downto n*WIDTH)<=std_logic_vector(totals(n));
 end generate;
 process(clk,reset_p)
 variable next_counts:counts_t;
 begin
  if reset_p='1' then
   totals<=(others=>(others=>'0'));snapshot<=(others=>'0');
  elsif rising_edge(clk) then
   next_counts:=totals;
   for n in 0 to COUNT-1 loop
    if events(n)='1' then next_counts(n):=totals(n)+1;end if;
   end loop;
   totals<=next_counts;
   -- Capture includes events on this edge; reads must not clear totals.
   if capture='1' then
    for n in 0 to COUNT-1 loop
     snapshot((n+1)*WIDTH-1 downto n*WIDTH)<=std_logic_vector(next_counts(n));
    end loop;
   end if;
  end if;
 end process;
end;
