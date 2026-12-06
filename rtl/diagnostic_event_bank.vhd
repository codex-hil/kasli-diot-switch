-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
-- Lifetime source counters plus on-demand coherent destination snapshots.
-- Source events must be synchronous to src_clk; no pulse synchronizers used.
entity diagnostic_event_bank is
 generic(COUNT:positive:=4; WIDTH:positive:=64;META_WIDTH:natural:=0);
 port(src_clk,dst_clk,reset_p:in std_logic;
      events:in std_logic_vector(COUNT-1 downto 0);
      request:in std_logic;
      busy,valid,completed:out std_logic;
      generation:out std_logic_vector(31 downto 0);
      data:out std_logic_vector(COUNT*WIDTH+META_WIDTH-1 downto 0);
      metadata:in std_logic_vector(META_WIDTH-1 downto 0):=(others=>'0'));
end;
architecture rtl of diagnostic_event_bank is
 signal release_pipe:std_logic_vector(1 downto 0):="11";
 signal live:std_logic_vector(COUNT*WIDTH-1 downto 0);
 signal payload:std_logic_vector(COUNT*WIDTH+META_WIDTH-1 downto 0);
 attribute ASYNC_REG:string;
 attribute ASYNC_REG of release_pipe:signal is "TRUE";
begin
 process(src_clk,reset_p) begin
  if reset_p='1' then release_pipe<="11";
  elsif rising_edge(src_clk) then release_pipe<=release_pipe(0)&'0';end if;
 end process;
 counters:entity work.event_counters generic map(COUNT,WIDTH)
  port map(src_clk,release_pipe(1),events,'0',open,live);
 payload<=metadata&live;
 mailbox:entity work.diagnostic_snapshot generic map(COUNT*WIDTH+META_WIDTH)
  port map(src_clk,dst_clk,reset_p,payload,request,busy,valid,completed,generation,data);
 -- At the capture edge the mailbox sees totals from the preceding source edge.
 -- This is a precise snapshot boundary, not loss of that edge's events: later
 -- captures include them. No stale intermediate snapshot register is connected.
end;
