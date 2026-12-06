-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity event_counters_tb is end;
architecture test of event_counters_tb is
 signal clk:std_logic:='0';
 signal rst,cap:std_logic:='0';
 signal ev:std_logic_vector(2 downto 0):="000";
 signal wide:std_logic_vector(191 downto 0);
 signal narrow:std_logic_vector(23 downto 0);
 signal done:boolean:=false;
begin
 clk<=not clk after 5 ns when not done else '0';
 u64:entity work.event_counters generic map(3,64) port map(clk,rst,ev,cap,wide,open);
 u8:entity work.event_counters generic map(3,8) port map(clk,rst,ev,cap,narrow,open);
 process
 procedure tick is begin wait until rising_edge(clk);wait for 1 ns;end;
 begin
 rst<='1';wait for 2 ns;
 assert unsigned(wide)=0 severity failure;
 rst<='0';
 -- Concurrent full-rate events, including the capture edge.
 ev<="101";
 for n in 1 to 1025 loop
  if n=300 then cap<='1';else cap<='0';end if;
  tick;
  if n>=300 then
   assert unsigned(wide(63 downto 0))=300 and unsigned(wide(191 downto 128))=300
    report "snapshot changed without capture or lost events" severity failure;
  end if;
 end loop;
 ev<="010";cap<='1';tick;
 assert unsigned(wide(63 downto 0))=1025 and unsigned(wide(127 downto 64))=1
  and unsigned(wide(191 downto 128))=1025 report "counter conservation" severity failure;
 assert unsigned(narrow(7 downto 0))=1 and unsigned(narrow(15 downto 8))=1
  report "modulo rollover" severity failure;
 ev<="000";tick;
 assert unsigned(wide(63 downto 0))=1025 report "capture cleared totals" severity failure;
 -- Asynchronous reset also clears a stale published snapshot off-clock.
 wait for 1 ns;rst<='1';wait for 1 ns;
 assert unsigned(wide)=0 and unsigned(narrow)=0 report "async reset" severity failure;
 tick;rst<='0';ev<="111";tick;
 assert unsigned(wide(63 downto 0))=1 and unsigned(wide(127 downto 64))=1
  and unsigned(wide(191 downto 128))=1 report "reset recovery" severity failure;
 report "All tests completed." severity note;done<=true;wait;
 end process;
end;
