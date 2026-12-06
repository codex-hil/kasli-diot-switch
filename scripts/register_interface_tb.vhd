library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cfgbus_common.all;
entity register_interface_tb is end;
architecture tb of register_interface_tb is
 signal clk:std_logic:='0';signal rst:std_logic:='1';
 signal cyc,stb,we,ack,err:std_logic:='0';
 signal adr:std_logic_vector(17 downto 0):=(others=>'0');
 signal din,dout:std_logic_vector(31 downto 0):=(others=>'0');
 signal sel:std_logic_vector(3 downto 0):="1111";
 signal cmd:cfgbus_cmd;signal rep:cfgbus_ack:=cfgbus_idle;
 signal nw,nr:integer:=0;
begin
 clk<=not clk after 4 ns;
 u:entity work.register_interface port map(clk=>clk,rst=>rst,wb_cyc=>cyc,wb_stb=>stb,
 wb_we=>we,wb_adr=>adr,wb_dat_w=>din,wb_sel=>sel,wb_dat_r=>dout,wb_ack=>ack,wb_err=>err,
 cmd=>cmd,reply=>rep);
 responder:process(clk) begin if rising_edge(clk) then
 rep<=cfgbus_idle;
 if cmd.wrcmd='1' then nw<=nw+1;end if;
 if cmd.rdcmd='1' then
  nr<=nr+1;
  if cmd.devaddr=1 then rep<=cfgbus_reply(x"12345678");end if;
 end if;
 end if;end process;
 test:process
 procedure tick is begin wait until rising_edge(clk);wait for 1 ns;end;
 procedure request(write_flag:std_logic;dev:integer) is begin
  cyc<='1';stb<='1';we<=write_flag;adr<=std_logic_vector(to_unsigned(dev*1024,18));
 end;
 begin
 tick;tick;rst<='0';tick;
 request('1',1);
 loop tick;exit when ack='1';assert err='0' severity failure;end loop;
 tick;cyc<='0';stb<='0';tick;tick;tick;
 assert nw=1 report "Duplicate write command" severity failure;
 request('0',1);
 loop tick;exit when ack='1';assert err='0' severity failure;end loop;
 assert dout=x"12345678" report "Incorrect read data" severity failure;
 tick;cyc<='0';stb<='0';tick;tick;tick;
 assert nr=1 report "Duplicate read command" severity failure;
 request('0',7);
 loop tick;exit when err='1';assert ack='0' severity failure;end loop;
 tick;cyc<='0';stb<='0';tick;tick;
 assert nr=2 report "Duplicate command after ERR termination" severity failure;
 request('0',1);tick;rst<='1';tick;cyc<='0';stb<='0';tick;
 assert ack='0' and err='0' report "Bus response during reset" severity failure;
 report "All tests completed.";wait;
 end process;
end;
