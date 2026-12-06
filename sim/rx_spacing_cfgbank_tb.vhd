-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;use work.cfgbus_common.all;
entity rx_spacing_cfgbank_tb is end;
architecture tb of rx_spacing_cfgbank_tb is
 signal src,dst,rst,run:std_logic:='0';signal done:boolean:=false;
 signal live:std_logic_vector(767 downto 0):=(others=>'0');
 signal cmd:cfgbus_cmd:=CFGBUS_CMD_NULL;signal ack:cfgbus_ack;
begin
 src<=not src after 4 ns when run='1' and not done else '0';dst<=not dst after 5 ns when not done else '0';cmd.clk<=dst;cmd.reset_p<=rst;
 dut:entity work.rx_spacing_cfgbank generic map(PORT_INDEX=>2,TIMEOUT_CYCLES=>32) port map(src,rst,live,cmd,ack);
 process
  procedure tick is begin wait until rising_edge(dst);wait for 1 ns;end;
  procedure idle(n:natural) is begin for i in 1 to n loop tick;end loop;end;
  procedure wr(value:natural;strobe:std_logic_vector(3 downto 0):="0001") is begin
   cmd.regaddr<=64;cmd.wdata<=std_logic_vector(to_unsigned(value,32));cmd.wstrb<=strobe;cmd.wrcmd<='1';tick;cmd.wrcmd<='0';tick;
  end;
  procedure rd(addr:natural;expected:natural) is begin
   cmd.regaddr<=64+addr;cmd.rdcmd<='1';tick;
   assert ack.rdack='1' and ack.rderr='0' and unsigned(ack.rdata)=expected report "RX CSR addr"&integer'image(addr)&" expected"&integer'image(expected) severity failure;
   cmd.rdcmd<='0';tick;
  end;
  procedure payload(tag:natural) is begin for k in 0 to 23 loop live(32*k+31 downto 32*k)<=std_logic_vector(to_unsigned(tag+k,32));end loop;end;
 begin
  rst<='1';run<='1';idle(5);rst<='0';cmd.devaddr<=9;idle(15);
  rd(0,0);rd(1,0);rd(2,12);rd(3,65536);rd(4,0);
  payload(100);wr(1);idle(20);rd(0,2);rd(1,1);for k in 0 to 23 loop rd(4+k,100+k);end loop;
  payload(200);idle(3);rd(4,100); -- published snapshot remains stable
  run<='0';idle(3);wr(1);rd(0,1);rd(4,0);wr(1);idle(45);
  rd(0,12);rd(1,1);for k in 0 to 23 loop rd(4+k,0);end loop;
  -- Source returns after cancellation of the timed-out transaction; no stale publish.
  run<='1';idle(40);rd(0,12);rd(1,1);rd(4,0);wr(5);idle(20);rd(0,2);rd(1,2);rd(4,200);
  payload(300);wr(1);wr(2);idle(20);rd(0,16);rd(1,2);rd(4,0);
  payload(400);wr(5);idle(20);rd(0,2);rd(1,3);for k in 0 to 23 loop rd(4+k,400+k);end loop;
  wr(3);rd(0,6);rd(1,3);rd(4,400);wr(4);rd(0,2);
  wr(1,"0010");idle(8);rd(1,3); -- byte strobe0 absent does not trigger
  cmd.regaddr<=32;cmd.rdcmd<='1';tick;assert ack.rdack='0' and ack.rderr='0' report "Port window alias" severity failure;cmd.rdcmd<='0';tick;
  cmd.regaddr<=64+28;cmd.rdcmd<='1';tick;assert ack.rdack='0' and ack.rderr='1' report "Reserved register accepted" severity failure;cmd.rdcmd<='0';tick;
  -- Shared global reset also works with the source stopped; timeout is bounded again.
  run<='0';rst<='1';idle(3);rst<='0';idle(15);rd(0,0);rd(1,0);wr(1);idle(45);rd(0,8);rd(4,0);
  run<='1';idle(20);wr(5);idle(20);rd(0,2);rd(1,1);rd(4,400);
  report "PASS RX CSR24halves coherent/frozen,stopped-clock timeout,zero-on-invalid,busyreject,lateACK,cancel,recovery,strobe,address and globalreset. All tests completed.";
  done<=true;wait;
 end process;
 process begin wait for 30 us;assert done report "RX CSR watchdog" severity failure;wait;end process;
end;
