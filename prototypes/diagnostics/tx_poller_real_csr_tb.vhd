library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cfgbus_common.all;
entity tx_poller_real_csr_tb is end;
architecture test of tx_poller_real_csr_tb is
 component panel_tx_overflow_poller is port(
 start:in std_logic;busy,valid,completed:out std_logic;error:out std_logic_vector(2 downto 0);
 data:out std_logic_vector(255 downto 0);generation:out std_logic_vector(31 downto 0);
 cyc,stb,we:out std_logic;adr:out std_logic_vector(17 downto 0);
 dat_w:out std_logic_vector(31 downto 0);sel:out std_logic_vector(3 downto 0);
 dat_r:in std_logic_vector(31 downto 0);ack,err,sys_clk,sys_rst:in std_logic);
 end component;
 signal sc,dc,rst,start,busy,valid,completed,cyc,stb,we,ack,err,enabled:std_logic:='0';
 signal running:boolean:=true;signal done:boolean:=false;
 signal error:std_logic_vector(2 downto 0);signal data:std_logic_vector(255 downto 0);
 signal generation:std_logic_vector(31 downto 0);
 signal adr:std_logic_vector(17 downto 0);signal wd,rd:std_logic_vector(31 downto 0);
 signal sel:std_logic_vector(3 downto 0);signal cmd:cfgbus_cmd;signal reply:cfgbus_ack;
 signal request,b,v,c:std_logic;signal gen:std_logic_vector(31 downto 0);
 signal payload:std_logic_vector(255 downto 0);signal events:std_logic_vector(3 downto 0);
 signal total:natural:=0;
begin
 dc<=not dc after 5 ns when not done else '0';
 process begin wait for 7 ns;
 if running then sc<=not sc;else sc<='0';end if;
 if done then wait;end if;end process;
 events<=enabled & '0' & enabled & enabled;
 process(sc) begin if rising_edge(sc) and enabled='1' then total<=total+1;end if;end process;
 bank:entity work.diagnostic_event_bank generic map(COUNT=>4)
 port map(sc,cmd.clk,rst,events,request,b,v,c,gen,payload);
 csr:entity work.diagnostic_cfgbus generic map(DEV_ADDR=>6,COUNT=>4)
 port map(cmd,reply,b,v,gen,payload,request);
 bridge:entity work.register_interface port map(dc,rst,cyc,stb,we,adr,wd,sel,rd,ack,err,cmd,reply);
 master:panel_tx_overflow_poller port map(start,busy,valid,completed,error,data,generation,
 cyc,stb,we,adr,wd,sel,rd,ack,err,dc,rst);
 process(dc) begin if rising_edge(dc) and cyc='1' and stb='1' then
 assert unsigned(adr(17 downto 10))=6 report "TX poller touched another device" severity failure;
 if we='1' then assert unsigned(adr(9 downto 0))=0 and wd=x"00000001" and sel="1111"
 report "TX poller wrote configuration" severity failure;end if;
 end if;end process;
 process
 variable saved:std_logic_vector(255 downto 0);variable saved_gen:std_logic_vector(31 downto 0);
 procedure tick is begin wait until rising_edge(dc);wait for 1 ns;end;
 procedure acquire is variable seen:boolean:=false;
 begin
 start<='1';tick;start<='0';
 for n in 1 to 700 loop tick;if completed='1' then seen:=true;exit;end if;end loop;
 assert seen report "unbounded TX poller" severity failure;
 end;
 procedure check_data is begin
 assert valid='1' and error="000" severity failure;
 assert unsigned(data(63 downto 0))=total and unsigned(data(127 downto 64))=total
 and unsigned(data(191 downto 128))=0 and unsigned(data(255 downto 192))=total
 report "TX poller real CSR conservation" severity failure;
 end;
 begin
 rst<='1';wait for 100 ns;tick;rst<='0';wait for 300 ns;
 enabled<='1';wait for 5 us;enabled<='0';wait for 200 ns;
 acquire;check_data;
 assert total>255 and unsigned(generation)=1 severity failure;
 saved:=data;saved_gen:=generation;
 running<=false;wait for 50 ns;acquire;
 assert valid='0' and error="010" and data=saved and generation=saved_gen
 report "failed acquisition overwrote previous successful data" severity failure;
 running<=true;wait for 1 us;acquire;check_data;
 assert unsigned(generation)>unsigned(saved_gen) severity failure;
 report "All tests completed. TX Migen/Wishbone/VHDL CSR, >255 event conservation, timeout retention and recovery.";
 done<=true;wait;
 end process;
end;
