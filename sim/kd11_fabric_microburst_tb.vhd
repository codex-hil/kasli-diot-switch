-- Unchanged production generator/port/core datapath, synthetic launch phases.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use ieee.std_logic_textio.all;
use std.textio.all;
use work.switch_types.all;
use work.cfgbus_common.all;
entity kd11_fabric_microburst_tb is generic(KBYTES:positive:=4;STEP_NS:natural:=0);end;
architecture tb of kd11_fabric_microburst_tb is
 type counts_t is array(0 to 11) of natural;
 signal clk,rst:std_logic:='0';signal done:boolean:=false;
 signal lc,start,rv,re,tv,abort_i:std_logic_vector(10 downto 0):=(others=>'0');
 signal rd,td:std_logic_vector(87 downto 0):=(others=>'0');
 signal ri:array_rx_m2s(11 downto 0);signal tx:array_tx_s2m(11 downto 0);signal ctrl:array_tx_m2s(11 downto 0);
 signal cfg:cfgbus_cmd:=CFGBUS_CMD_NULL;
 signal overflow:std_logic_vector(11 downto 0);signal causes:std_logic_vector(35 downto 0);signal faults:std_logic_vector(767 downto 0);
 signal rxdiag:std_logic_vector(59 downto 0);signal drops,received,inputs:counts_t:=(others=>0);
 type u64_array is array(0 to 6) of unsigned(63 downto 0);
 signal sent,rejected:u64_array;signal abort_all:std_logic_vector(11 downto 0);
 function period(p:natural) return time is begin if p<8 then return (8+p)*1 ns;else return 8 ns;end if;end;
begin
 clk<=not clk after 4 ns when not done else '0';cfg.clk<=clk;cfg.reset_p<=rst;abort_all<='0'&abort_i;
 clocks:for p in 0 to 10 generate
  process begin while not done loop wait for period(p)/2;lc(p)<=not lc(p);end loop;wait;end process;
  port_i:entity work.ethernet_port port map(tx_clk=>lc(p),rx_clk=>lc(p),reset_p=>rst,rx_enabled=>'1',tx_enabled=>'1',
   rx_data=>rd(8*p+7 downto 8*p),rx_valid=>rv(p),rx_error=>re(p),tx_data=>td(8*p+7 downto 8*p),tx_valid=>tv(p),tx_ready=>'1',rx_frame_abort=>abort_i(p),prx=>ri(p),ptx=>tx(p),pctrl=>ctrl(p));
  process(lc(p)) begin if rising_edge(lc(p)) and rst='0' then
   assert rxdiag(5*p+4 downto 5*p+1)="0000" report "Input PHY/CRC/revert/overflow error" severity failure;
   if rxdiag(5*p)='1' then inputs(p)<=inputs(p)+1;end if;
  end if;end process;
 end generate;
 generators:for p in 0 to 6 generate
  g:entity work.virtual_packet_generator generic map(PORT_ID=>p)
   port map(clk=>lc(p),reset=>rst,start=>start(p),stop=>'0',frame_count=>to_unsigned(1,32),period_cycles=>to_unsigned(100000,32),run_id=>to_unsigned(5000,32),bad_crc_sequence=>to_unsigned(0,32),frame_size=>to_unsigned(1514,16),destination=>x"FFFFFFFFFFFF",raw_data=>rd(8*p+7 downto 8*p),raw_dv=>rv(p),raw_error=>re(p),busy=>open,sent=>sent(p),rejected=>rejected(p));
  process begin wait until rst='1';wait until rst='0';wait for (20000+p*STEP_NS)*1 ns;
   wait until falling_edge(lc(p));start(p)<='1';wait until falling_edge(lc(p));start(p)<='0';wait;
  end process;
 end generate;
 idle:for p in 7 to 10 generate rd(8*p+7 downto 8*p)<=(others=>'0');rv(p)<='0';re(p)<='0';end generate;
 cpu:entity work.cpu_port port map(clk=>clk,rst=>'1',rx_data=>x"00",rx_valid=>'0',rx_last=>'0',rx_error=>'0',rx_ready=>open,tx_data=>open,tx_valid=>open,tx_last=>open,tx_ready=>'1',prx=>ri(11),ptx=>tx(11),pctrl=>ctrl(11));
 core:entity work.switch_core generic map(DEV_ADDR=>0,CORE_CLK_HZ=>125000000,PORT_COUNT=>12,DATAPATH_BYTES=>16,IBUF_KBYTES=>4,OBUF_KBYTES=>KBYTES,IBUF_PACKETS=>16,OBUF_PACKETS=>16,MAC_TABLE_SIZE=>64,SUPPORT_PAUSE=>false,SUPPORT_PTP=>false,SUPPORT_VLAN=>false,ALLOW_PRECOMMIT=>false)
  port map(forward_en=>"011111111111",ports_rx_data=>ri,ports_rx_abort=>abort_all,ports_tx_data=>tx,ports_tx_ctrl=>ctrl,err_ports=>open,err_switch=>open,errvec_t=>open,cfg_cmd=>cfg,cfg_ack=>open,log_txd=>open,scrub_req_t=>'0',core_clk=>clk,core_reset_p=>rst,rx_diag_events=>rxdiag,tx_overflow_events=>overflow,tx_low_reject_causes=>causes,tx_low_first_faults=>faults);
 process(clk) begin if rising_edge(clk) and rst='0' then
  for p in 0 to 11 loop
   assert (overflow(p)='1')=(causes(3*p+2 downto 3*p)/="000") report "Egress overflow/cause mismatch" severity failure;
   if overflow(p)='1' then assert causes(3*p+2 downto 3*p)="001" report "Non-data overflow cause" severity failure;drops(p)<=drops(p)+1;end if;
  end loop;
 end if;end process;
 monitors:for p in 7 to 10 generate
  process(lc(p))
   file wire:text open write_mode is "wire-k"&integer'image(KBYTES)&"-step"&integer'image(STEP_NS)&"-port"&integer'image(p)&".txt";
   variable row:line;variable offset:natural:=0;
  begin if rising_edge(lc(p)) and rst='0' then
   if tv(p)='1' then hwrite(row,td(8*p+7 downto 8*p));offset:=offset+1;
   elsif offset/=0 then assert offset=1526 report "Output frame length" severity failure;writeline(wire,row);offset:=0;received(p)<=received(p)+1;end if;
  end if;end process;
 end generate;
 process begin
  rst<='1';wait for 500 ns;rst<='0';wait for 350 us;
  for p in 0 to 6 loop assert sent(p)=1 and rejected(p)=0 and inputs(p)=1 report "Source/input conservation" severity failure;end loop;
  for p in 7 to 10 loop
   assert received(p)+drops(p)=7 report "Full fabric source=output+overflow conservation" severity failure;
   if KBYTES=16 or STEP_NS/=0 then assert drops(p)=0 report "Full fabric control lost frames" severity failure;
   else assert drops(p)>0 report "Aligned4KiB input did not reproduce overflow" severity failure;end if;
   report "FABRIC kbytes="&integer'image(KBYTES)&" step_ns="&integer'image(STEP_NS)&" port="&integer'image(p)&" sent=7 received="&integer'image(received(p))&" drops="&integer'image(drops(p));
  end loop;
  report "PASS actual generator/port/scheduler/core/FIFO synthetic phase test. All tests completed.";
  done<=true;wait;
 end process;
 process begin wait for 500 us;assert done report "Watchdog" severity failure;wait;end process;
end;
