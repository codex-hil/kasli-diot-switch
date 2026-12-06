library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
entity switch_traffic_tb is generic(P:positive:=2;W:positive:=16;BURST_FRAMES:positive:=16);end;
architecture tb of switch_traffic_tb is
 type frame_array is array(natural range<>) of std_logic_vector(511 downto 0);
@FRAMES@
 function octet(mode,src,seq,idx:integer) return std_logic_vector is
 begin
 if mode=0 and P=11 then return frames(6144+src*256+seq)(511-8*idx downto 504-8*idx);end if;
 return frames(mode*3072+src*256+seq)(511-8*idx downto 504-8*idx);end;
 type ints is array(natural range<>) of integer;
 type packet_t is array(0 to 63) of std_logic_vector(7 downto 0);
 type seen_t is array(0 to 11,0 to 19) of boolean;
 signal clk:std_logic:='0';signal rst:std_logic:='1';signal clocks:std_logic_vector(P-1 downto 0);
 signal rxd,txd:std_logic_vector(8*P-1 downto 0):=(others=>'0');
 signal rv:std_logic_vector(P-1 downto 0):=(others=>'0');signal tv,tr:std_logic_vector(P-1 downto 0):=(others=>'1');
 signal phase:integer:=0;signal counts:ints(0 to P-1):=(others=>0);
 signal first_eof,last_eof:ints(0 to P-1):=(others=>0);
 signal cv:std_logic;signal cyc,stb,we,ack,err:std_logic:='0';
 signal adr:std_logic_vector(17 downto 0):=(others=>'0');signal dout:std_logic_vector(31 downto 0);
 signal stalled:std_logic:='0';
begin
 assert P=2 or P=4 or P=8 or P=11 or P=12 severity failure;
 clk<=not clk after 4 ns;clocks<=(others=>clk);
 tr(0)<=not stalled;g:for i in 1 to P-1 generate tr(i)<='1';end generate;
 u:entity work.switch_system generic map(P=>P,W=>W)
 port map(clk=>clk,rst=>rst,rx_clk=>clocks,tx_clk=>clocks,rx_enabled=>(others=>'1'),tx_enabled=>(others=>'1'),
 rx_data=>rxd,rx_valid=>rv,rx_error=>(others=>'0'),tx_data=>txd,tx_valid=>tv,tx_ready=>tr,
 cpu_rx_data=>x"00",cpu_rx_valid=>'0',cpu_rx_last=>'0',cpu_rx_error=>'0',cpu_rx_ready=>open,
 cpu_tx_data=>open,cpu_tx_valid=>cv,cpu_tx_last=>open,cpu_tx_ready=>'1',
 wb_cyc=>cyc,wb_stb=>stb,wb_we=>we,wb_adr=>adr,wb_dat_w=>x"00000000",wb_sel=>"1111",wb_dat_r=>dout,wb_ack=>ack,wb_err=>err);
 monitor:process(clk)
 variable cycle:integer:=0;variable previous:integer:=0;variable idx:ints(0 to P-1):=(others=>0);
 variable expected:std_logic_vector(7 downto 0);variable packet:packet_t;variable seen:seen_t:=(others=>(others=>false));variable src,seq:integer;
 begin if rising_edge(clk) then
 cycle:=cycle+1;
 if rst='1' or phase/=previous then counts<=(others=>0);idx:=(others=>0);seen:=(others=>(others=>false));
 elsif phase>0 then
 assert cv='0' report "Known unicast unexpectedly reached CPU" severity failure;
 for i in 0 to P-1 loop
  if tv(i)='1' and tr(i)='1' then
   if phase=2 then assert i=0 report "Congestion escaped destination output" severity failure;end if;
   if idx(i)<7 then expected:=x"55";
   elsif idx(i)=7 then expected:=x"D5";
   elsif phase=1 then
    assert idx(i)<72 and counts(i)<BURST_FRAMES report "Pair burst extra data/frame" severity failure;
    if P=11 then src:=(i+P-1) mod P;else src:=(i/2)*2+1-(i mod 2);end if;
    expected:=octet(0,src,counts(i),idx(i)-8);
   else
    assert idx(i)<72 report "Congestion frame too long" severity failure;
    packet(idx(i)-8):=txd(8*i+7 downto 8*i);expected:=txd(8*i+7 downto 8*i);
   end if;
   assert txd(8*i+7 downto 8*i)=expected report "Traffic byte mismatch" severity failure;
   idx(i):=idx(i)+1;
  elsif tv(i)='0' and idx(i)>0 then
   assert idx(i)=72 report "Traffic frame truncated" severity failure;
   if phase=2 then
    src:=to_integer(unsigned(packet(11)))-1;seq:=to_integer(unsigned(packet(14)));
    assert src>0 and src<P and seq<20 report "Invalid congested packet identity" severity failure;
    assert not seen(src,seq) report "Congestion duplicated a packet" severity failure;seen(src,seq):=true;
    for b in 0 to 63 loop assert packet(b)=octet(1,src,seq,b) report "Congestion packet corrupted/FCS invalid" severity failure;end loop;
   end if;
   if phase=1 and counts(i)=31 then first_eof(i)<=cycle;end if;
   if phase=1 and counts(i)=BURST_FRAMES-1 then last_eof(i)<=cycle;end if;
   idx(i):=0;counts(i)<=counts(i)+1;
  end if;
 end loop;
 end if;previous:=phase;end if;end process;
 stimulus:process
 procedure tick is begin wait until rising_edge(clk);wait for 1 ns;end;
 procedure transmit(mode,seq,first,last:integer) is
 begin
 for b in 0 to 71 loop
  for i in first to last loop
   rv(i)<='1';
   if b<7 then rxd(8*i+7 downto 8*i)<=x"55";
   elsif b=7 then rxd(8*i+7 downto 8*i)<=x"D5";
   else rxd(8*i+7 downto 8*i)<=octet(mode,i,seq,b-8);end if;
  end loop;tick;
 end loop;rv<=(others=>'0');for b in 0 to 11 loop tick;end loop;
 end;
 procedure wb(write_op:std_logic;address:integer) is
 variable finished:boolean:=false;
 begin adr<=std_logic_vector(to_unsigned(address,18));we<=write_op;cyc<='1';stb<='1';
 for step in 0 to 63 loop tick;if ack='1' then finished:=true;exit;end if;end loop;
 assert finished and err='0' report "Statistics bus transaction failed" severity failure;
 cyc<='0';stb<='0';tick;tick;
 end;
 variable received:integer;
 begin
 for i in 0 to 15 loop tick;end loop;rst<='0';for i in 0 to 255 loop tick;end loop;
 -- Learn every source and let all warm-up floods drain before scoring.
 for i in 0 to P-1 loop transmit(0,0,i,i);for step in 0 to 399 loop tick;end loop;end loop;
 phase<=1;tick;tick;
 for seq in 0 to BURST_FRAMES-1 loop transmit(0,seq,0,P-1);end loop;
 for step in 0 to 2499 loop tick;end loop;
 for i in 0 to P-1 loop assert counts(i)=BURST_FRAMES report "Independent line-rate pairs lost frames" severity failure;end loop;
 if BURST_FRAMES>=128 then
 for i in 0 to P-1 loop
  report "RATE port="&integer'image(i)&" span="&integer'image(last_eof(i)-first_eof(i))&" target="&integer'image((BURST_FRAMES-32)*84);
  assert last_eof(i)-first_eof(i)<=(BURST_FRAMES-32)*84+8 report "Steady permutation/pair rate is below1Gb/s" severity failure;
 end loop;end if;
 report "PASS permutation/pairs:"&integer'image(BURST_FRAMES)&" min-size frames per physical port,84-cycle wire spacing";
 phase<=2;stalled<='1';tick;tick;
 for seq in 0 to 19 loop transmit(1,seq,1,P-1);end loop;
 stalled<='0';for step in 0 to 5999 loop tick;end loop;
 received:=counts(0);
 assert received>0 and received<20*(P-1) report "Expected bounded queue drops were not observed" severity failure;
 -- Refresh/snapshot then read port0 packed error counters (ConfigBus device1).
 wb('1',1024);for step in 0 to 127 loop tick;end loop;wb('0',1030);
 assert to_integer(unsigned(dout(23 downto 16)))=20*(P-1)-received report "Missing TX queue-overflow counter" severity failure;
 report "PASS congestion: received="&integer'image(received)&" submitted="&integer'image(20*(P-1));
 -- Recovery must accept another valid burst after draining.
 phase<=1;tick;tick;for seq in 0 to BURST_FRAMES-1 loop transmit(0,seq,0,P-1);end loop;
 for step in 0 to 2499 loop tick;end loop;
 for i in 0 to P-1 loop assert counts(i)=BURST_FRAMES report "Queue did not recover" severity failure;end loop;
 report "All tests completed.";wait;
 end process;
end;
