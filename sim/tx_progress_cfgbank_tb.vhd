-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cfgbus_common.all;
entity tx_progress_cfgbank_tb is end;
architecture test of tx_progress_cfgbank_tb is
 signal src,dst,rst,run:std_logic:='0';
 signal done:boolean:=false;
 signal live:std_logic_vector(511 downto 0):=(others=>'0');
 signal cmd:cfgbus_cmd:=CFGBUS_CMD_NULL;
 signal ack:cfgbus_ack;
begin
 src<=not src after 4 ns when not done and run='1' else '0';
 dst<=not dst after 5 ns when not done else '0';cmd.clk<=dst;cmd.reset_p<=rst;
 dut:entity work.tx_progress_cfgbank generic map(PORT_INDEX=>2)
  port map(src,rst,live,cmd,ack);
 process
 procedure tick is begin wait until rising_edge(dst);wait for 1 ns;end;
 procedure rd(addr:natural;expected:std_logic_vector(31 downto 0)) is begin
  cmd.regaddr<=64+addr;cmd.rdcmd<='1';tick;
  assert ack.rdack='1' and ack.rderr='0' and ack.rdata=expected
   report "TX progress CSR mismatch addr" & integer'image(addr) severity failure;
  cmd.rdcmd<='0';tick;
 end;
 procedure request is begin
  cmd.regaddr<=64;cmd.wdata<=x"00000001";cmd.wstrb<="0001";cmd.wrcmd<='1';tick;cmd.wrcmd<='0';tick;
 end;
 procedure wait_complete is begin
  for n in 1 to 20 loop tick;end loop;
 end;
 procedure payload(tag:natural) is begin
  for n in 0 to 15 loop live(32*n+31 downto 32*n)<=std_logic_vector(to_unsigned(tag+n,32));end loop;
 end;
 begin
 rst<='1';run<='1';wait for 31 ns;rst<='0';cmd.devaddr<=7;wait_complete;
 rd(0,x"00000000");rd(2,x"00000008");payload(100);wait for 13 ns;
 request;wait_complete;rd(0,x"00000002");rd(1,x"00000001");
 for n in 0 to 15 loop rd(4+n,std_logic_vector(to_unsigned(100+n,32)));end loop;
 -- Live source changing does not alter published coherent bank.
 payload(200);wait_complete;rd(4,x"00000064");
 run<='0';wait for 20 ns;request;wait_complete;
 rd(0,x"00000001");rd(1,x"00000001");rd(4,x"00000064");
 -- Busy request is rejected without replacing the outstanding request.
 request;rd(0,x"00000005");run<='1';wait_complete;
 rd(0,x"00000006");rd(1,x"00000002");
 for n in 0 to 15 loop rd(4+n,std_logic_vector(to_unsigned(200+n,32)));end loop;
 -- Reset while source stopped invalidates old bank; no fresh claim until resume.
 run<='0';rst<='1';wait for 30 ns;rst<='0';wait_complete;
 rd(0,x"00000000");payload(300);request;wait_complete;rd(0,x"00000001");
 run<='1';wait_complete;rd(0,x"00000002");rd(1,x"00000001");rd(4,x"0000012C");
 -- Address decode: another port's window must not acknowledge here.
 cmd.regaddr<=32;cmd.rdcmd<='1';tick;assert ack.rdack='0' severity failure;cmd.rdcmd<='0';tick;
 cmd.regaddr<=84;cmd.rdcmd<='1';tick;assert ack.rdack='0' and ack.rderr='1' severity failure;
 report "PASS TX progress coherent CSR:16 halves, frozen payload, stopped clock busy invalid, rejected busy request, reset stopped/recovery/address isolation";
 report "All tests completed.";done<=true;wait;
 end process;
end;
