-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.switch_types.all;
entity ethernet_tx_progress_reset_tb is end;
architecture test of ethernet_tx_progress_reset_tb is
 signal clk,rst,run,observed:std_logic:='0';
 signal done:boolean:=false;
 signal words:std_logic_vector(511 downto 0);
begin
 clk<=not clk after 4 ns when run='1' and not done else '0';
 dut:entity work.ethernet_port generic map(TX_PROGRESS_DIAGNOSTICS=>true)
 port map(tx_clk=>clk,rx_clk=>clk,reset_p=>rst,rx_enabled=>'1',tx_enabled=>'1',
 rx_data=>x"00",rx_valid=>'0',rx_error=>'0',tx_data=>open,tx_valid=>open,
 tx_ready=>'0',rx_frame_abort=>open,prx=>open,ptx=>TX_S2M_IDLE,pctrl=>open,
 tx_link_observed=>'1',tx_progress_words=>words,tx_reset_observed=>observed);
 process
 variable before:natural;
 procedure tick is begin wait until rising_edge(clk);wait for 1 ns;end;
 procedure released is begin
  for n in 1 to 9 loop tick;assert unsigned(words(63 downto 0))=0 report "Monitor history escaped local global-reset release chain" severity failure;end loop;
  tick;assert unsigned(words(63 downto 0))=1 severity failure;
 end;
 begin
 rst<='1';wait for 21 ns;rst<='0';wait for 19 ns;run<='1';released;
 for n in 1 to 7 loop tick;end loop;
 before:=to_integer(unsigned(words(63 downto 0)));
 wait until falling_edge(clk);observed<='1';tick;tick;
 wait until falling_edge(clk);observed<='0';tick;
 assert unsigned(words(447 downto 384))=1 report "Observed reset edge missing" severity failure;
 assert unsigned(words(63 downto 0))=before+3 report "Observed reset cleared history" severity failure;
 assert unsigned(words(511 downto 448))=2 report "Observed reset inactivity count mismatch" severity failure;
 assert unsigned(words(191 downto 128))=0 report "Idle READY low counted as blocked" severity failure;
 wait until falling_edge(clk);run<='0';rst<='1';wait for 13 ns;rst<='0';wait for 23 ns;
 -- No source edges occurred: held live vector is old, not a fresh snapshot.
 assert unsigned(words(63 downto 0))=before+3 severity failure;
 run<='1';released;
 assert unsigned(words(447 downto 384))=0 report "Global reset did not clear reset history" severity failure;
 report "PASS port monitor reset:9-stage global release, stopped clock start/restart, observed reset history preservation and idle filter";
 report "All tests completed.";done<=true;wait;
 end process;
end;
