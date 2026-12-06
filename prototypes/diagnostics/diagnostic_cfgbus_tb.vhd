-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
use work.cfgbus_common.all;
entity diagnostic_cfgbus_tb is end;
architecture test of diagnostic_cfgbus_tb is
 signal clk:std_logic:='0';signal done:boolean:=false;
 signal cmd:cfgbus_cmd:=CFGBUS_CMD_NULL;
 signal ack:cfgbus_ack;signal replies:cfgbus_ack_array(1 downto 0);signal req1:std_logic;
 signal busy,valid,req:std_logic:='0';
 signal generation:std_logic_vector(31 downto 0):=x"12345678";
 signal data:std_logic_vector(127 downto 0):=x"FEDCBA98765432100123456789ABCDEF";
begin
 clk<=not clk after 5 ns when not done else '0';cmd.clk<=clk;
 u:entity work.diagnostic_cfgbus generic map(4,2,0,16) port map(cmd,replies(0),busy,valid,generation,data,req);
 ack<=cfgbus_merge(replies);
 u1:entity work.diagnostic_cfgbus generic map(4,2,16,16)
  port map(cmd,replies(1),busy,valid,generation,data,req1);
 process
 procedure tick is begin wait until rising_edge(clk);wait for 1 ns;end;
 procedure rd(a:natural;expected:cfgbus_word) is begin
  cmd.regaddr<=a;cmd.rdcmd<='1';tick;
  assert ack.rdack='1' and ack.rderr='0' and ack.rdata=expected
   report "CSR read mismatch" severity failure;
  cmd.rdcmd<='0';tick;assert ack.rdack='0' and ack.rderr='0' severity failure;
 end;
 procedure wr(a:natural;value:cfgbus_word;sel:cfgbus_wstrb;expected_req:std_logic) is begin
  cmd.regaddr<=a;cmd.wdata<=value;cmd.wstrb<=sel;cmd.wrcmd<='1';wait for 1 ns;
  assert req1='0' report "request leaked into other port bank" severity failure;
  assert req=expected_req report "request qualification" severity failure;
  tick;cmd.wrcmd<='0';tick;assert req='0' severity failure;
 end;
 begin
 cmd.reset_p<='1';tick;cmd.reset_p<='0';cmd.devaddr<=4;tick;
 rd(0,x"00000000");rd(1,x"12345678");rd(2,x"00000002");rd(3,x"00010000");
 valid<='1';rd(0,x"00000002");
 rd(16,x"00000002");rd(17,x"12345678");rd(20,x"89ABCDEF");
 rd(4,x"89ABCDEF");rd(5,x"01234567");rd(6,x"76543210");rd(7,x"FEDCBA98");
 wr(0,x"00000001","0000",'0');wr(0,x"00000001","0010",'0');
 wr(1,x"00000001","1111",'0');wr(4,x"FFFFFFFF","1111",'0');rd(4,x"89ABCDEF");
 wr(0,x"00000001","0001",'1');
 busy<='1';valid<='0';wr(0,x"00000001","0001",'0');rd(0,x"00000005");
 wr(0,x"00000004","0010",'0');rd(0,x"00000005");
 wr(0,x"00000005","0001",'0');rd(0,x"00000005"); -- rejection wins clear
 wr(0,x"00000004","0001",'0');rd(0,x"00000001");
 cmd.regaddr<=8;cmd.rdcmd<='1';tick;assert ack.rderr='1' and ack.rdack='0' severity failure;
 cmd.devaddr<=5;cmd.regaddr<=0;tick;assert ack=cfgbus_idle severity failure;
 cmd.rdcmd<='0';wr(0,x"00000001","1111",'0');
 cmd.devaddr<=4;wr(0,x"00000001","0001",'0');
 cmd.reset_p<='1';tick;cmd.reset_p<='0';busy<='0';rd(0,x"00000000");
 report "All tests completed." severity note;done<=true;wait;
 end process;
end;
