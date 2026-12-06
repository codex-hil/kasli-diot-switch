-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
entity rx_spacing_system_tb is end;
architecture tb of rx_spacing_system_tb is
 type bytes_t is array(natural range<>) of std_logic_vector(7 downto 0);
 constant F0:bytes_t(0 to 63):=(x"02",x"00",x"00",x"00",x"00",x"02",x"02",x"00",x"00",x"00",x"00",x"01",x"88",x"B5",x"03",x"14",x"25",x"36",x"47",x"58",x"69",x"7A",x"8B",x"9C",x"AD",x"BE",x"CF",x"E0",x"F1",x"02",x"13",x"24",x"35",x"46",x"57",x"68",x"79",x"8A",x"9B",x"AC",x"BD",x"CE",x"DF",x"F0",x"01",x"12",x"23",x"34",x"45",x"56",x"67",x"78",x"89",x"9A",x"AB",x"BC",x"CD",x"DE",x"EF",x"00",x"2F",x"14",x"B4",x"C1");
 constant F1:bytes_t(0 to 63):=(x"02",x"00",x"00",x"00",x"00",x"01",x"02",x"00",x"00",x"00",x"00",x"02",x"88",x"B5",x"03",x"14",x"25",x"36",x"47",x"58",x"69",x"7A",x"8B",x"9C",x"AD",x"BE",x"CF",x"E0",x"F1",x"02",x"13",x"24",x"35",x"46",x"57",x"68",x"79",x"8A",x"9B",x"AC",x"BD",x"CE",x"DF",x"F0",x"01",x"12",x"23",x"34",x"45",x"56",x"67",x"78",x"89",x"9A",x"AB",x"BC",x"CD",x"DE",x"EF",x"00",x"6B",x"B6",x"29",x"ED");
 type word_array is array(0 to 1) of std_logic_vector(15 downto 0);
 type bit_array is array(0 to 1) of std_logic_vector(1 downto 0);
 type nat_array is array(0 to 1) of natural;
 signal cc,rst:std_logic:='0';signal done,checking:boolean:=false;
 signal txclocks:std_logic_vector(1 downto 0);
 signal rc,run,rv,observed:std_logic_vector(1 downto 0):=(others=>'0');
 signal rxd:std_logic_vector(15 downto 0):=(others=>'0');signal td:word_array;signal tv:bit_array;
 signal cv:std_logic_vector(1 downto 0);signal counts:nat_array:=(others=>0);
 signal cy,st,we,ack,err:std_logic:='0';signal adr:std_logic_vector(17 downto 0):=(others=>'0');signal wd,rd:std_logic_vector(31 downto 0):=(others=>'0');
begin
 cc<=not cc after 4 ns when not done else '0';txclocks<=(others=>cc);
 clocks:for i in 0 to 1 generate rc(i)<=not rc(i) after 4 ns when run(i)='1' and not done else '0';end generate;
 off_core:entity work.switch_system generic map(P=>2,W=>8,IBUF_KBYTES=>4,DEFAULT_PORT_MASK=>x"00000003")
 port map(clk=>cc,rst=>rst,rx_clk=>rc,tx_clk=>txclocks,rx_enabled=>"11",tx_enabled=>"11",rx_data=>rxd,rx_valid=>rv,rx_error=>"00",tx_data=>td(0),tx_valid=>tv(0),tx_ready=>"11",cpu_rx_data=>x"00",cpu_rx_valid=>'0',cpu_rx_last=>'0',cpu_rx_error=>'0',cpu_rx_ready=>open,cpu_tx_data=>open,cpu_tx_valid=>cv(0),cpu_tx_last=>open,cpu_tx_ready=>'1',wb_cyc=>'0',wb_stb=>'0',wb_we=>'0',wb_adr=>(others=>'0'),wb_dat_w=>(others=>'0'),wb_sel=>"1111",wb_dat_r=>open,wb_ack=>open,wb_err=>open,rx_reset_observed=>observed);
 on_core:entity work.switch_system generic map(P=>2,W=>8,IBUF_KBYTES=>4,DEFAULT_PORT_MASK=>x"00000003",RX_SPACING_DIAGNOSTICS=>true)
 port map(clk=>cc,rst=>rst,rx_clk=>rc,tx_clk=>txclocks,rx_enabled=>"11",tx_enabled=>"11",rx_data=>rxd,rx_valid=>rv,rx_error=>"00",tx_data=>td(1),tx_valid=>tv(1),tx_ready=>"11",cpu_rx_data=>x"00",cpu_rx_valid=>'0',cpu_rx_last=>'0',cpu_rx_error=>'0',cpu_rx_ready=>open,cpu_tx_data=>open,cpu_tx_valid=>cv(1),cpu_tx_last=>open,cpu_tx_ready=>'1',wb_cyc=>cy,wb_stb=>st,wb_we=>we,wb_adr=>adr,wb_dat_w=>wd,wb_sel=>"1111",wb_dat_r=>rd,wb_ack=>ack,wb_err=>err,rx_reset_observed=>observed);
 process(cc)
  variable offset:nat_array:=(others=>0);variable expected:std_logic_vector(7 downto 0);
 begin if rising_edge(cc) and checking then
  assert tv(0)=tv(1) and cv="00" report "Monitor changed forwarding/CPU behavior" severity failure;
  for portnum in 0 to 1 loop
   if tv(1)(portnum)='1' then
    assert td(0)(8*portnum+7 downto 8*portnum)=td(1)(8*portnum+7 downto 8*portnum) report "Passive tap changed output byte" severity failure;
    if offset(portnum)<7 then expected:=x"55";elsif offset(portnum)=7 then expected:=x"D5";
    elsif portnum=0 then expected:=F1(offset(portnum)-8);else expected:=F0(offset(portnum)-8);end if;
    assert td(1)(8*portnum+7 downto 8*portnum)=expected report "Output payload/FCS" severity failure;
    offset(portnum):=offset(portnum)+1;
   elsif offset(portnum)>0 then
    assert offset(portnum)=72 report "Output frame length" severity failure;offset(portnum):=0;counts(portnum)<=counts(portnum)+1;
   end if;
  end loop;
 end if;end process;
 process
  procedure tick is begin wait until rising_edge(cc);wait for 1 ns;end;
  procedure cycles(n:natural) is begin for i in 1 to n loop tick;end loop;end;
  procedure inject(portnum:natural;signal source_clock:in std_logic) is variable b:std_logic_vector(7 downto 0);
  begin
   for i in 0 to 71 loop
    wait until falling_edge(source_clock);rv(portnum)<='1';
    if i<7 then b:=x"55";elsif i=7 then b:=x"D5";elsif portnum=0 then b:=F0(i-8);else b:=F1(i-8);end if;
    rxd(8*portnum+7 downto 8*portnum)<=b;
   end loop;
   wait until falling_edge(source_clock);rv(portnum)<='0';
  end;
  procedure wb(w:std_logic;portnum,reg,value:natural:=0) is variable hit:boolean:=false;
  begin
   adr<=std_logic_vector(to_unsigned(9216+32*portnum+reg,18));wd<=std_logic_vector(to_unsigned(value,32));we<=w;cy<='1';st<='1';
   for i in 1 to 40 loop tick;if ack='1' then hit:=true;exit;end if;end loop;
   assert hit and err='0' report "System spacing Wishbone" severity failure;cy<='0';st<='0';tick;tick;
  end;
  procedure capture(portnum:natural) is variable fresh:boolean:=false;
  begin
   wb('1',portnum,0,1);
   for i in 1 to 50 loop wb('0',portnum,0);if rd(0)='0' and rd(1)='1' then fresh:=true;exit;end if;end loop;
   assert fresh report "System spacing snapshot did not finish" severity failure;
  end;
 begin
  run<="11";rst<='1';cycles(20);rst<='0';cycles(200);checking<=true;
  inject(0,rc(0));cycles(300);inject(1,rc(1));cycles(300);
  assert counts(0)=1 and counts(1)=1 severity failure;
  capture(0);wb('0',0,4);assert unsigned(rd)=1 report "Initial RX0 EOF count" severity failure;
  capture(1);wb('0',1,4);assert unsigned(rd)=1 severity failure;
  wait until falling_edge(rc(0));run(0)<='0';wait for 1 ns;observed(0)<='1';wait for 2 ns;observed(0)<='0';cycles(3);
  wb('1',0,0,1);inject(1,rc(1));cycles(400);
  assert counts(0)=2 and counts(1)=1 report "Forwarding stopped/reset during diagnostic timeout" severity failure;
  wb('0',0,0);assert rd(4 downto 0)="01000" report "No bounded per-port timeout" severity failure;
  wb('0',0,1);assert unsigned(rd)=1 severity failure;wb('0',0,4);assert unsigned(rd)=0 report "Stale timeout data" severity failure;
  capture(1);wb('0',1,4);assert unsigned(rd)=2 report "Independent RX1 snapshot failed" severity failure;
  run(0)<='1';cycles(40);wb('0',0,0);assert rd(1)='0' report "Late reply published after timeout" severity failure;
  wb('1',0,0,5);cycles(40);wb('0',0,0);assert rd(4 downto 0)="00010" severity failure;
  wb('0',0,4);assert unsigned(rd)=1 report "Diagnostic timeout/reset erased monitor lifetime" severity failure;
  inject(0,rc(0));cycles(300);capture(0);wb('0',0,4);assert unsigned(rd)=2 severity failure;
  assert counts(0)=2 and counts(1)=2 severity failure;
  report "PASS full2switch passive on/off byte-cycle equivalence,CRC/FDB forwarding during RX0 stopped snapshot timeout,port isolation,late reply rejection,lifetime preservation/recovery. All tests completed.";
  done<=true;wait;
 end process;
 process begin wait for 80 us;assert done report "System spacing watchdog" severity failure;wait;end process;
end;
