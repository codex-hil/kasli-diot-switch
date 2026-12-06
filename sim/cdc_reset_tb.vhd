library ieee;use ieee.std_logic_1164.all;
entity cdc_reset_tb is generic(HOLD_MIN:integer:=7);end;
architecture tb of cdc_reset_tb is
 signal clk,rst,ro:std_logic:='0';signal run:std_logic:='1';
begin
 process begin wait for 4 ns;if run='1' then clk<=not clk;end if;end process;
 u:entity work.sync_reset generic map(HOLD_MIN=>HOLD_MIN) port map(rst,ro,clk);
 process
 procedure tick is begin wait until rising_edge(clk);wait for 1 ps;end;
 procedure release_check is begin
 for i in 1 to HOLD_MIN+1 loop tick;assert ro='1' report "Reset released too early" severity failure;end loop;
 tick;assert ro='0' report "Reset did not release" severity failure;
 end;
 begin
 rst<='1';wait for 1 ns;assert ro='1' severity failure;rst<='0';release_check;
 -- Repeated asynchronous assertion/release pulses, including sub-cycle gaps.
 for n in 0 to 19 loop
 wait for 1300 ps;rst<='1';wait for 100 ps;assert ro='1' report "Asynchronous assertion failed" severity failure;
 rst<='0';wait for 1700 ps;assert ro='1' report "Short low pulse released reset" severity failure;
 rst<='1';wait for 100 ps;rst<='0';release_check;
 end loop;
 run<='0';wait for 8 ns;rst<='1';wait for 100 ps;assert ro='1' severity failure;
 rst<='0';wait for 50 ns;assert ro='1' report "Stopped-clock reset released" severity failure;
 run<='1';release_check;
 report "All tests completed.";wait;
 end process;
end;
