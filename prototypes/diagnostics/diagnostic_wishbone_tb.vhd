-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cfgbus_common.all;
entity diagnostic_wishbone_tb is end;
architecture test of diagnostic_wishbone_tb is
 signal sc,dc,rst,request,busy,valid,completed:std_logic:='0';
 signal running:boolean:=true;signal done:boolean:=false;
 signal enabled:std_logic:='0';signal events:std_logic_vector(1 downto 0);
 signal total:natural:=0;
 signal data:std_logic_vector(127 downto 0);signal gen:std_logic_vector(31 downto 0);
 signal cmd:cfgbus_cmd;signal reply:cfgbus_ack;
 signal cyc,stb,we,ack,err:std_logic:='0';
 signal adr:std_logic_vector(17 downto 0):=(others=>'0');
 signal wd,rd:std_logic_vector(31 downto 0):=(others=>'0');
 signal sel:std_logic_vector(3 downto 0):="1111";
begin
 dc<=not dc after 5 ns when not done else '0';
 process begin wait for 7 ns;if running then sc<=not sc;else sc<='0';end if;if done then wait;end if;end process;
 events<=(others=>enabled);
 process(sc,rst) begin
  if rst='1' then total<=0;elsif rising_edge(sc) and enabled='1' then total<=total+1;end if;
 end process;
 bank:entity work.diagnostic_event_bank generic map(2,64)
  port map(sc,cmd.clk,rst,events,request,busy,valid,completed,gen,data);
 csr:entity work.diagnostic_cfgbus generic map(4,2)
  port map(cmd,reply,busy,valid,gen,data,request);
 bridge:entity work.register_interface port map(dc,rst,cyc,stb,we,adr,wd,sel,rd,ack,err,cmd,reply);
 process
 procedure tick is begin wait until rising_edge(dc);wait for 1 ns;end;
 procedure transaction(a:natural;writing:std_logic;value:cfgbus_word;
                       variable result:out cfgbus_word;expect_error:boolean:=false) is
 variable response:boolean:=false;
 begin
  adr<=std_logic_vector(to_unsigned(a,18));we<=writing;wd<=value;cyc<='1';stb<='1';
  for n in 1 to 45 loop tick;
   assert not(ack='1' and err='1') report "ACK and ERR together" severity failure;
   if ack='1' or err='1' then response:=true;exit;end if;
  end loop;
  assert response report "Wishbone response timeout" severity failure;
  if expect_error then assert err='1' severity failure;
  else assert ack='1' and err='0' severity failure;end if;
  result:=rd;cyc<='0';stb<='0';tick;tick;
 end;
 procedure readword(a:natural;variable result:out cfgbus_word) is begin transaction(4096+a,'0',x"00000000",result);end;
 procedure writeword(value:cfgbus_word) is variable unused:cfgbus_word;begin transaction(4096,'1',value,unused);end;
 procedure fresh is
 variable status:cfgbus_word;variable ready:boolean:=false;
 begin
  writeword(x"00000001");
  for n in 1 to 20 loop readword(0,status);if status(1 downto 0)="10" then ready:=true;exit;end if;end loop;
  assert ready report "snapshot polling timeout" severity failure;
  assert status(2)='0' report "accepted request falsely rejected" severity failure;
 end;
 variable result,low,high,before_gen,after_gen:cfgbus_word;
 variable expected:natural;
 begin
 rst<='1';tick;rst<='0';wait for 100 ns;enabled<='1';wait for 5 us;
 fresh;readword(1,before_gen);assert unsigned(before_gen)=1 severity failure;
 readword(4,low);wait for 200 ns;readword(5,high);
 assert unsigned(high)=0 and unsigned(low)>255 report "split read incorrect" severity failure;
 readword(6,result);assert result=low report "cross-channel snapshot incoherent" severity failure;
 readword(1,after_gen);assert before_gen=after_gen severity failure;
 enabled<='0';wait for 30 ns;expected:=total;fresh;readword(4,result);
 assert unsigned(result)=expected report "Wishbone lost source events" severity failure;
 -- No source clocks: normal CSR traffic still works, freshness stays pending.
 running<=false;wait for 30 ns;writeword(x"00000001");writeword(x"00000001");
 readword(0,result);assert result(2 downto 0)="101" report "busy/rejected status" severity failure;
 readword(4,result);assert unsigned(result)=expected report "stopped clock changed published data" severity failure;
 readword(1,result);assert unsigned(result)=2 severity failure;
 writeword(x"00000004");readword(0,result);assert result(2 downto 0)="001" severity failure;
 running<=true;wait for 200 ns;readword(0,result);assert result(2 downto 0)="010" severity failure;
 readword(1,result);assert unsigned(result)=3 severity failure;
 transaction(4104,'0',x"00000000",result,true); -- unmapped CSR error
 transaction(5120,'0',x"00000000",result,true); -- absent device bridge timeout
 readword(4,result);assert unsigned(result)=expected report "no recovery after bus error" severity failure;
 -- Cancel a pending bank request globally while source clock is stopped.
 running<=false;wait for 30 ns;writeword(x"00000001");rst<='1';tick;tick;rst<='0';
 running<=true;wait for 100 ns;readword(0,result);assert result(2 downto 0)="000" severity failure;
 fresh;readword(4,result);assert unsigned(result)=0 severity failure;
 readword(1,result);assert unsigned(result)=1 severity failure;
 report "Exact Wishbone event conservation: " & integer'image(expected) severity note;
 report "All tests completed." severity note;done<=true;wait;
 end process;
end;
