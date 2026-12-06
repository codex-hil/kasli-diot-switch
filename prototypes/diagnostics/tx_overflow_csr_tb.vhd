-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cfgbus_common.all;
entity tx_overflow_csr_tb is end;
architecture test of tx_overflow_csr_tb is
 signal sc,dc,rst,req,busy,valid,completed:std_logic:='0';
 signal done:boolean:=false;
 signal events:std_logic_vector(3 downto 0):=(others=>'0');
 signal data:std_logic_vector(255 downto 0);
 signal gen:std_logic_vector(31 downto 0);
 signal cmd:cfgbus_cmd:=CFGBUS_CMD_NULL;
 signal ack:cfgbus_ack;
begin
 sc<=not sc after 4 ns when not done else '0';
 dc<=not dc after 5 ns when not done else '0';
 cmd.clk<=dc;cmd.reset_p<=rst;
 bank:entity work.diagnostic_event_bank generic map(COUNT=>4)
 port map(sc,dc,rst,events,req,busy,valid,completed,gen,data);
 csr:entity work.diagnostic_cfgbus generic map(DEV_ADDR=>6,COUNT=>4)
 port map(cmd,ack,busy,valid,gen,data,req);
 process
 procedure tick is begin wait until rising_edge(dc);wait for 1 ns;end;
 procedure rd(a:natural;expected:natural) is begin
  cmd.regaddr<=a;cmd.rdcmd<='1';tick;
  assert ack.rdack='1' and ack.rderr='0' and unsigned(ack.rdata)=expected
   report "TX CSR read mismatch address " & integer'image(a) severity failure;
  cmd.rdcmd<='0';tick;
 end;
 procedure capture(expected_gen:natural) is
 variable finished:boolean:=false;
 begin
  cmd.regaddr<=0;cmd.wdata<=x"00000001";cmd.wstrb<="0001";cmd.wrcmd<='1';tick;
  cmd.wrcmd<='0';
  for i in 1 to 40 loop tick;if completed='1' then finished:=true;exit;end if;end loop;
  assert finished and valid='1' and busy='0' severity failure;
  rd(1,expected_gen);rd(0,2);
 end;
 procedure totals(a,b,c,d:natural) is begin
  rd(4,a);rd(5,0);rd(6,b);rd(7,0);rd(8,c);rd(9,0);rd(10,d);rd(11,0);
 end;
 begin
 rst<='1';wait for 23 ns;rst<='0';cmd.devaddr<=6;wait for 100 ns;
 rd(2,4);rd(3,65536);capture(1);totals(0,0,0,0);
 -- Consecutive pulses are distinct events, including the CPU channel.
 wait until falling_edge(sc);events<="1001";
 for i in 1 to 300 loop wait until rising_edge(sc);end loop;
 wait until falling_edge(sc);events<="0110";
 for i in 1 to 17 loop wait until rising_edge(sc);end loop;
 wait until falling_edge(sc);events<="0000";wait for 40 ns;
 capture(2);totals(300,17,17,300);
 -- Reads and captures are not consume-on-read, and >255 does not saturate.
 totals(300,17,17,300);capture(3);totals(300,17,17,300);
 wait until falling_edge(sc);events<="0101";
 wait until rising_edge(sc);wait until falling_edge(sc);events<="0000";
 wait for 40 ns;totals(300,17,17,300); -- held snapshot, not live words
 capture(4);totals(301,17,18,300);
 cmd.devaddr<=5;cmd.regaddr<=0;cmd.rdcmd<='1';tick;
 assert ack=cfgbus_idle report "device 6 responds to another device" severity failure;
 cmd.rdcmd<='0';cmd.devaddr<=6;
 rst<='1';wait for 13 ns;rst<='0';wait for 100 ns;
 capture(1);totals(0,0,0,0);
 report "All tests completed." severity note;done<=true;wait;
 end process;
end;
