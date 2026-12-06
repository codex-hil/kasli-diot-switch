library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.textio.all;
use work.cfgbus_common.all;
entity kd07_pipeline_real_csr_tb is end;
architecture test of kd07_pipeline_real_csr_tb is
 component kd07_pipeline is port(
 start:in std_logic;busy:out std_logic;links:in std_logic_vector(2 downto 0);
 tx,packet_done,valid,completed:out std_logic;error:out std_logic_vector(2 downto 0);
 error_source:out std_logic_vector(2 downto 0);
 data:out std_logic_vector(4543 downto 0);generations:out std_logic_vector(223 downto 0);
 cyc,stb,we:out std_logic;adr:out std_logic_vector(17 downto 0);
 dat_w:out std_logic_vector(31 downto 0);sel:out std_logic_vector(3 downto 0);
 dat_r:in std_logic_vector(31 downto 0);ack,err,sys_clk,sys_rst:in std_logic);
 end component;
 signal dc,rst,start,busy,uart_tx,packet_done,valid,completed,cyc,stb,we,ack,err,enabled:std_logic:='0';
 signal done:boolean:=false;signal running:boolean:=true;signal sc:std_logic_vector(3 downto 0):=(others=>'0');
 signal error:std_logic_vector(2 downto 0);signal error_source:std_logic_vector(2 downto 0);
 signal all_data:std_logic_vector(4543 downto 0);signal all_gens:std_logic_vector(223 downto 0);
 signal pc:std_logic_vector(2 downto 0):=(others=>'0');
 signal progress_payload:std_logic_vector(1535 downto 0);
 signal rx_data:std_logic_vector(1727 downto 0);signal tx_data:std_logic_vector(1279 downto 0);
 signal rx_generations:std_logic_vector(95 downto 0);signal tx_generation:std_logic_vector(31 downto 0);
 signal adr:std_logic_vector(17 downto 0);signal wd,rd:std_logic_vector(31 downto 0);
 signal sel:std_logic_vector(3 downto 0);signal cmd:cfgbus_cmd;
 signal replies:cfgbus_ack_array(6 downto 0);signal reply:cfgbus_ack;
 type counts_t is array(0 to 3) of natural;signal totals:counts_t:=(others=>0);
 signal byte_count:natural:=0;
begin
 dc<=not dc after 5 ns when not done else '0';
 clocks:for p in 0 to 3 generate
  process begin wait for (7+p)*1 ns;
   sc(p)<=not sc(p);
   if done then wait;end if;
  end process;
  process(sc(p)) begin if rising_edge(sc(p)) and enabled='1' then totals(p)<=totals(p)+1;end if;end process;
 end generate;
 rx_banks:for p in 0 to 2 generate
  signal request,b,v,c:std_logic;signal gen:std_logic_vector(31 downto 0);
  signal payload:std_logic_vector(575 downto 0);signal events:std_logic_vector(7 downto 0);
 begin
  events<="0000000" & enabled;
  bank:entity work.diagnostic_event_bank generic map(COUNT=>8,META_WIDTH=>64)
   port map(sc(p),cmd.clk,rst,events,request,b,v,c,gen,payload,(others=>'0'));
  csr:entity work.diagnostic_cfgbus generic map(DEV_ADDR=>4,COUNT=>9,BASE_ADDR=>32*p,WINDOW_WORDS=>32)
   port map(cmd,replies(p),b,v,gen,payload,request);
 end generate;
 tx_bank:block
  signal request,b,v,c:std_logic;signal gen:std_logic_vector(31 downto 0);
  signal payload:std_logic_vector(1279 downto 0);signal events:std_logic_vector(15 downto 0);signal metadata:std_logic_vector(255 downto 0);
 begin
  events<=(15=>enabled,8=>enabled,4=>enabled,3=>enabled,1=>enabled,0=>enabled,others=>'0');
  metadata<=x"800200000021002000000000000000000000000000000000800A0000002E002D" when totals(3)>0 and enabled='0' else (others=>'0');
  bank:entity work.diagnostic_event_bank generic map(COUNT=>16,META_WIDTH=>256)
   port map(sc(3),cmd.clk,rst,events,request,b,v,c,gen,payload,metadata);
  csr:entity work.diagnostic_cfgbus generic map(DEV_ADDR=>6,COUNT=>20)
   port map(cmd,replies(3),b,v,gen,payload,request);
 end block;
 progress_banks:for p in 0 to 2 generate
  signal live:std_logic_vector(511 downto 0);
 begin
  process begin wait for (8+p)*1 ns;
   if p/=1 or running then pc(p)<=not pc(p);else pc(p)<='0';end if;
   if done then wait;end if;
  end process;
  live(63 downto 0)<=x"00000001" & std_logic_vector(to_unsigned(1000+p,32));
  live(127 downto 64)<=x"0000000100000032";
  live(191 downto 128)<=std_logic_vector(to_unsigned(20,64));
  live(255 downto 192)<=std_logic_vector(to_unsigned(2,64));
  live(319 downto 256)<=std_logic_vector(to_unsigned(10,64));
  live(383 downto 320)<=std_logic_vector(to_unsigned(1,64));
  live(447 downto 384)<=std_logic_vector(to_unsigned(1,64));
  live(511 downto 448)<=std_logic_vector(to_unsigned(5,64));
  progress_payload(512*p+511 downto 512*p)<=live;
  bank:entity work.tx_progress_cfgbank generic map(PORT_INDEX=>p)
   port map(pc(p),rst,live,cmd,replies(4+p));
 end generate;
 rx_data<=all_data(1727 downto 0);tx_data<=all_data(3007 downto 1728);
 rx_generations<=all_gens(95 downto 0);tx_generation<=all_gens(127 downto 96);
 reply<=cfgbus_merge(replies);
 bridge:entity work.register_interface port map(dc,rst,cyc,stb,we,adr,wd,sel,rd,ack,err,cmd,reply);
 master:kd07_pipeline port map(start,busy,"111",uart_tx,packet_done,valid,completed,error,error_source,
 all_data,all_gens,cyc,stb,we,adr,wd,sel,rd,ack,err,dc,rst);
 -- Decode physical UART bits at divisor4: bit period40ns, sample centers.
 process
  file output:text open write_mode is "uart_bytes.txt";
  variable linebuf:line;variable value:natural;
 begin
  wait until falling_edge(uart_tx);wait for 60 ns;value:=0;
  for b in 0 to 7 loop
   if uart_tx='1' then value:=value+2**b;end if;wait for 40 ns;
  end loop;
  assert uart_tx='1' report "UART stop bit" severity failure;
  write(linebuf,value);writeline(output,linebuf);byte_count<=byte_count+1;
 end process;
 process
  variable saved_rx:std_logic_vector(1727 downto 0);variable saved_tx:std_logic_vector(1279 downto 0);
  procedure tick is begin wait until rising_edge(dc);wait for 1 ns;end;
  procedure acquire is variable seen:boolean:=false;
  begin
   start<='1';tick;start<='0';
   for i in 1 to 10000 loop tick;if completed='1' then seen:=true;exit;end if;end loop;
   assert seen report "Unbounded combined acquisition" severity failure;
  end;
  procedure drain is variable seen:boolean:=false;
  begin
   for i in 1 to 25000 loop tick;if packet_done='1' then seen:=true;exit;end if;end loop;
   assert seen report "Unbounded UART" severity failure;
  end;
  procedure check_data is begin
   assert valid='1' and error="000" and error_source="000" severity failure;
   for p in 0 to 2 loop
    assert unsigned(rx_data(576*p+63 downto 576*p))=totals(p) severity failure;
    assert unsigned(rx_data(576*p+575 downto 576*p+64))=0 severity failure;
   end loop;
   assert unsigned(tx_data(63 downto 0))=totals(3) and unsigned(tx_data(127 downto 64))=totals(3)
    and unsigned(tx_data(191 downto 128))=0 and unsigned(tx_data(255 downto 192))=totals(3) severity failure;
   for i in 4 to 15 loop
    if i=4 or i=8 or i=15 then assert unsigned(tx_data(64*i+63 downto 64*i))=totals(3) severity failure;
    else assert unsigned(tx_data(64*i+63 downto 64*i))=0 severity failure;end if;
   end loop;
   assert all_data(4543 downto 3008)=progress_payload report "Progress64bit fields mismatch" severity failure;
   assert tx_data(1087 downto 1024)=x"800A0000002E002D" and tx_data(1279 downto 1216)=x"8002000000210020" severity failure;
  end;
 begin
  rst<='1';wait for 100 ns;tick;rst<='0';wait for 300 ns;
  enabled<='1';wait for 6 us;enabled<='0';wait for 200 ns;
  acquire;check_data;saved_rx:=rx_data;saved_tx:=tx_data;drain;
  running<=false;wait for 50 ns;acquire;
  assert valid='0' and error="010" and error_source="100" and rx_data=saved_rx and tx_data=saved_tx
   report "Progress1 timeout partial publication" severity failure;drain;
  running<=true;wait for 1 us;acquire;check_data;drain;
  for i in 1 to 10 loop tick;end loop;
  assert byte_count=1809 report "Wrong UART byte count" severity failure;
  report "All tests completed. Combined actual CSR RX/TX/progress3 -> Migen -> KD07 UART1809 bytes; progress1 timeout and recovery.";
  done<=true;wait;
 end process;
 process begin wait for 1100 us;assert done report "Mixed pipeline watchdog" severity failure;wait;end process;
end;
