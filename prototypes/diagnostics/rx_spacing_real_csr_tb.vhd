library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cfgbus_common.all;
entity rx_spacing_real_csr_tb is end;
architecture test of rx_spacing_real_csr_tb is
 component panel_rx_spacing_poller is port(
 start:in std_logic;busy,valid,completed:out std_logic;error:out std_logic_vector(2 downto 0);
 data:out std_logic_vector(767 downto 0);generation:out std_logic_vector(31 downto 0);
 cyc,stb,we:out std_logic;adr:out std_logic_vector(17 downto 0);
 dat_w:out std_logic_vector(31 downto 0);sel:out std_logic_vector(3 downto 0);
 dat_r:in std_logic_vector(31 downto 0);ack,err,sys_clk,sys_rst:in std_logic);
 end component;
 signal sc,dc,rst,start,busy,valid,completed,cyc,stb,we,ack,err:std_logic:='0';
 signal running:boolean:=true;signal done:boolean:=false;
 signal error:std_logic_vector(2 downto 0);signal data,live:std_logic_vector(767 downto 0):=(others=>'0');
 signal generation:std_logic_vector(31 downto 0);
 signal adr:std_logic_vector(17 downto 0);signal wd,rd:std_logic_vector(31 downto 0);
 signal sel:std_logic_vector(3 downto 0);signal cmd:cfgbus_cmd;signal reply:cfgbus_ack;
begin
 dc<=not dc after 5 ns when not done else '0';
 process begin wait for 7 ns;if running then sc<=not sc;else sc<='0';end if;if done then wait;end if;end process;
 bank:entity work.rx_spacing_cfgbank generic map(PORT_INDEX=>2)
 port map(sc,rst,live,cmd,reply);
 bridge:entity work.register_interface port map(dc,rst,cyc,stb,we,adr,wd,sel,rd,ack,err,cmd,reply);
 master:panel_rx_spacing_poller port map(start,busy,valid,completed,error,data,generation,
 cyc,stb,we,adr,wd,sel,rd,ack,err,dc,rst);
 process(dc) begin if rising_edge(dc) and cyc='1' and stb='1' then
 assert unsigned(adr(17 downto 10))=9 and unsigned(adr(9 downto 0))>=64 and unsigned(adr(9 downto 0))<96
 report "Progress poller escaped physical port2 window" severity failure;
 if we='1' then assert unsigned(adr(9 downto 0))=64 and wd=x"00000005" and sel="1111" report "Unexpected configuration write" severity failure;end if;
 end if;end process;
 process
 variable saved:std_logic_vector(767 downto 0);variable saved_gen:std_logic_vector(31 downto 0);
 procedure tick is begin wait until rising_edge(dc);wait for 1 ns;end;
 procedure acquire is variable seen:boolean:=false;begin
 start<='1';tick;start<='0';
 for n in 1 to 1800 loop tick;if completed='1' then seen:=true;exit;end if;end loop;
 assert seen report "Unbounded progress poller" severity failure;
 end;
 procedure payload(tag:natural) is begin
 for n in 0 to 11 loop
 live(64*n+31 downto 64*n)<=std_logic_vector(to_unsigned(tag+n,32));
 live(64*n+63 downto 64*n+32)<=std_logic_vector(to_unsigned(16#70000000#+tag+2*n,32));
 end loop;
 end;
 begin
 rst<='1';wait for 100 ns;tick;rst<='0';wait for 300 ns;payload(1000);wait for 50 ns;
 acquire;assert valid='1' and error="000" and data=live and unsigned(generation)=1 report "Mixed progress first snapshot/64bit payload mismatch" severity failure;
 saved:=data;saved_gen:=generation;running<=false;wait for 50 ns;payload(2000);acquire;
 assert valid='0' and error="100" and unsigned(data)=0 and unsigned(generation)=0 report "Stopped source published stale data or failed to report bank timeout" severity failure;
 running<=true;wait for 1 us;acquire;
 assert valid='1' and error="000" and data=live and unsigned(generation)>unsigned(saved_gen) report "Mixed progress failed to recover" severity failure;
 report "All tests completed. PASS real VHDL device9 mailbox/CSR/Wishbone to generated Migen poller; twelve64bit words, port2 isolation, stopped-clock timeout zeroing/recovery.";
 done<=true;wait;
 end process;
 process begin wait for 100 us;assert done report "Mixed progress watchdog" severity failure;wait;end process;
end;
