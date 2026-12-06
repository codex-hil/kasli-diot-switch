library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cfgbus_common.all;
entity fifo_trace_cfgbank_tb is end;
architecture test of fifo_trace_cfgbank_tb is
 signal sc,dc:std_logic:='0';signal cmd:cfgbus_cmd:=CFGBUS_CMD_NULL;signal ack:cfgbus_ack;
 signal mi:natural range 0 to 63;signal md:std_logic_vector(255 downto 0):=(others=>'0');
begin
 sc<=not sc after 7 ns;dc<=not dc after 5 ns;cmd.clk<=dc;
 dut:entity work.fifo_trace_cfgbank generic map(TIMEOUT_CYCLES=>128) port map(sc,'0','1','0','0',4,4,mi,md,cmd,ack);
 process(sc) begin if rising_edge(sc) then md<=(others=>'0');md(31 downto 0)<=std_logic_vector(to_unsigned(1000+mi,32));end if;end process;
 process
 procedure tick is begin wait until rising_edge(dc);wait for 1 ns;end;
 procedure wr(a:natural;v:natural) is begin cmd.regaddr<=a;cmd.wdata<=std_logic_vector(to_unsigned(v,32));cmd.wstrb<="0001";cmd.wrcmd<='1';tick;cmd.wrcmd<='0';tick;end;
 procedure rd(a:natural;variable v:out cfgbus_word) is begin cmd.regaddr<=a;cmd.rdcmd<='1';tick;assert ack.rdack='1' and ack.rderr='0' severity failure;v:=ack.rdata;cmd.rdcmd<='0';tick;end;
 variable word:cfgbus_word;variable completed:boolean:=false;
 begin
 cmd.reset_p<='1';tick;cmd.reset_p<='0';cmd.devaddr<=8;for i in 1 to 10 loop tick;end loop;
 rd(4,word);assert word=x"00010000" severity failure;rd(5,word);assert unsigned(word)=14 severity failure;
 rd(8,word);assert unsigned(word)=0 severity failure;
 wr(0,1);for i in 1 to 4 loop tick;end loop;rd(2,word);assert unsigned(word)=1 severity failure;
 wr(1,3);wr(0,2);wr(1,2);rd(1,word);assert unsigned(word)=3 report "Busy index write changed active index" severity failure;
 for i in 1 to 100 loop rd(0,word);if word(1)='1' then completed:=true;exit;end if;end loop;
 assert completed and word(2)='1' and word(6 downto 4)="000" severity failure;
 rd(8,word);assert unsigned(word)=1003 severity failure;rd(18,word);assert unsigned(word)=259 severity failure;
 wr(0,4);rd(0,word);assert word(3)='0' severity failure;
 wr(1,64);rd(0,word);assert word(3)='1' severity failure;rd(1,word);assert unsigned(word)=3 severity failure;
 wr(0,4);rd(0,word);assert word(3)='0' severity failure;
 cmd.regaddr<=6;cmd.rdcmd<='1';tick;assert ack.rderr='1' and ack.rdack='0' severity failure;cmd.rdcmd<='0';tick;
 cmd.devaddr<=9;cmd.regaddr<=0;cmd.rdcmd<='1';tick;assert ack.rderr='0' and ack.rdack='0' severity failure;
 report "All tests completed.";wait;
 end process;
end;
