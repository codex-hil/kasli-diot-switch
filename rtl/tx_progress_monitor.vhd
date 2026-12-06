-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
-- Passive, source-clock telemetry. monitor_reset is the global history reset;
-- monitor_reset release must be synchronous to clk; assertion is sampled.
-- port_reset/link_up are TX-synchronous observed data; no CDC is hidden here.
-- port_reset never clears lifetime diagnostics.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity tx_progress_monitor is
 port(clk,monitor_reset,port_reset,link_up,tx_valid,tx_ready:in std_logic;
      words:out std_logic_vector(511 downto 0));
end;
architecture rtl of tx_progress_monitor is
 type counters is array(0 to 7) of unsigned(63 downto 0);
 signal total:counters:=(others=>(others=>'0'));
 signal run_length:unsigned(63 downto 0):=(others=>'0');
 signal prior_block,prior_link,prior_reset:std_logic:='0';
 constant MAXIMUM:unsigned(63 downto 0):=(others=>'1');
begin
 -- Word order: sampled cycles, accepted byte cycles, blocked valid cycles,
 -- blocked episodes, longest blocked run, link-down edges, reset-rise edges,
 -- inactive cycles. All clock cycles are local TX cycles, not timestamps.
 outputs:for n in 0 to 7 generate
  words(64*n+63 downto 64*n)<=std_logic_vector(total(n));
 end generate;
 process(clk)
  variable blocked,active:boolean;
  variable next_run:unsigned(63 downto 0);
 begin
  if rising_edge(clk) then
   if monitor_reset='1' then
    total<=(others=>(others=>'0'));run_length<=(others=>'0');
    prior_block<='0';prior_link<='0';prior_reset<='0';
   else
    active:=port_reset='0' and link_up='1';
    blocked:=active and tx_valid='1' and tx_ready='0';
    total(0)<=total(0)+1;
    if active and tx_valid='1' and tx_ready='1' then total(1)<=total(1)+1;end if;
    if blocked then
     total(2)<=total(2)+1;
     if prior_block='0' then total(3)<=total(3)+1;end if;
     next_run:=run_length;
     if next_run/=MAXIMUM then next_run:=next_run+1;end if;
     run_length<=next_run;
     if next_run>total(4) then total(4)<=next_run;end if;
     prior_block<='1';
    else run_length<=(others=>'0');prior_block<='0';end if;
    if prior_link='1' and link_up='0' then total(5)<=total(5)+1;end if;
    if prior_reset='0' and port_reset='1' then total(6)<=total(6)+1;end if;
    if not active then total(7)<=total(7)+1;end if;
    prior_link<=link_up;prior_reset<=port_reset;
   end if;
  end if;
 end process;
end;
