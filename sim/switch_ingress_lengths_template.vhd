library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
entity switch_ingress_lengths_tb is generic(IBUF_KBYTES:positive:=2;FRAMES:positive:=256;FAULT_DUP:boolean:=false;BACKGROUND:boolean:=true;FAULT_BG_DUP:boolean:=false;PHASE_SET:natural:=0;WARMUP_DELAY_US:natural:=0);end;
architecture tb of switch_ingress_lengths_tb is
 type frame_array is array(0 to 2) of std_logic_vector(12143 downto 0);
 constant fixtures:frame_array:=( @FRAMES@ );
 type crc_row is array(0 to 255) of std_logic_vector(31 downto 0);
 type crc_array is array(0 to 2) of crc_row;
 constant crcs:crc_array:=( @CRCS@ );
 type bg_array is array(0 to 5) of std_logic_vector(511 downto 0);
 constant bg_fixtures:bg_array:=( @BACKGROUND@ );
 type packet_array is array(0 to 1517) of std_logic_vector(7 downto 0);
 type seen_array is array(0 to 255) of boolean;
 type ints is array(0 to 2) of integer;
 signal clk:std_logic:='0';signal rxclk:std_logic_vector(2 downto 0):=(others=>'0');
 signal txclk:std_logic_vector(2 downto 0);
 signal rst,go,score:std_logic:='1';signal done:std_logic_vector(2 downto 0):=(others=>'0');
 signal rd,td:std_logic_vector(23 downto 0):=(others=>'0');signal rv,tv:std_logic_vector(2 downto 0):=(others=>'0');
 signal counts,bg_counts:ints:=(others=>0);signal cv:std_logic;
 function frame_length(src,seq:integer) return integer is
 begin
 case (src+seq) mod 4 is
 when 0=>return 64;when 1=>return 65;when 2=>return 512;when others=>return 1518;
 end case;end;
 function phase(n:integer) return time is
 begin if PHASE_SET=0 then return n*1 ns;else return n*1703 ps+113 ps;end if;end;
 function octet(src,seq,idx:integer) return std_logic_vector is
 begin
 if idx=14 then return std_logic_vector(to_unsigned(seq,8));
 elsif idx>=frame_length(src,seq)-4 then return crcs(src)(seq)(31-8*(idx-frame_length(src,seq)+4) downto 24-8*(idx-frame_length(src,seq)+4));
 else return fixtures(src)(12143-8*idx downto 12136-8*idx);end if;
 end;
 function bg_octet(seq,idx:integer) return std_logic_vector is
 begin return bg_fixtures(seq)(511-8*idx downto 504-8*idx);end;
begin
 assert WARMUP_DELAY_US<=50 report "Warmup delay exceeds fixed score window" severity failure;
 assert PHASE_SET<=1 report "Closed phase set exceeded" severity failure;
 assert FRAMES>=8 report "Background insertion requires at least 8 main frames" severity failure;
 assert FRAMES<=256 report "Tag fixture range exceeded" severity failure;
 clk<=not clk after 4 ns;txclk<=(others=>clk);
 u:entity work.switch_system generic map(P=>3,W=>8,IBUF_KBYTES=>IBUF_KBYTES,DEFAULT_PORT_MASK=>x"00000007")
 port map(clk=>clk,rst=>rst,rx_clk=>rxclk,tx_clk=>txclk,rx_enabled=>"111",tx_enabled=>"111",
 rx_data=>rd,rx_valid=>rv,rx_error=>"000",tx_data=>td,tx_valid=>tv,tx_ready=>"111",
 cpu_rx_data=>x"00",cpu_rx_valid=>'0',cpu_rx_last=>'0',cpu_rx_error=>'0',cpu_rx_ready=>open,
 cpu_tx_data=>open,cpu_tx_valid=>cv,cpu_tx_last=>open,cpu_tx_ready=>'1',
 wb_cyc=>'0',wb_stb=>'0',wb_we=>'0',wb_adr=>(others=>'0'),wb_dat_w=>(others=>'0'),wb_sel=>"1111",wb_dat_r=>open,wb_ack=>open,wb_err=>open);
 ports:for n in 0 to 2 generate
  constant half_period:time:=4 ns+(n-1)*200 fs;
 begin
  process begin wait for phase(n);loop wait for half_period;rxclk(n)<=not rxclk(n);end loop;end process;
  process
   procedure send(seq:integer;is_bg:boolean:=false) is
    variable last_byte:integer:=frame_length(n,seq)+7;
   begin
    if is_bg then last_byte:=71;end if;
    for b in 0 to last_byte loop
     wait until falling_edge(rxclk(n));rv(n)<='1';
     if b<7 then rd(8*n+7 downto 8*n)<=x"55";
     elsif b=7 then rd(8*n+7 downto 8*n)<=x"D5";
     elsif is_bg then rd(8*n+7 downto 8*n)<=bg_octet(seq,b-8);
     else rd(8*n+7 downto 8*n)<=octet(n,seq,b-8);end if;
    end loop;
    wait until falling_edge(rxclk(n));rv(n)<='0';
    for b in 0 to 10 loop wait until falling_edge(rxclk(n));end loop;
    -- Each main frame has its own wire length plus 12 IFG and 25 idle cycles.
    if BACKGROUND and not is_bg then
     for b in 1 to 25 loop wait until falling_edge(rxclk(n));end loop;
    end if;
   end;
  begin
   wait until rst='0';wait for WARMUP_DELAY_US*1 us;for k in 0 to 100 loop wait until falling_edge(rxclk(n));end loop;
   report "WARMUP_BEGIN port="&integer'image(n)&" time="&time'image(now);
   send(255);report "WARMUP_DONE port="&integer'image(n)&" time="&time'image(now);wait until go='1';
   report "SCORE_BEGIN port="&integer'image(n)&" time="&time'image(now);
   for k in 1 to FRAMES loop
    if FAULT_DUP and n=0 and k=2 then send(0);else send(k-1);end if;
    if BACKGROUND and n=0 and k=8 then
     for j in 0 to 5 loop
      if FAULT_BG_DUP and j=1 then send(0,true);else send(j,true);end if;
     end loop;
    end if;
    if k mod 16=0 then report "INPUT_SENT port="&integer'image(n)&" frames="&integer'image(k)&" time="&time'image(now);end if;
   end loop;done(n)<='1';wait;
  end process;
  process(clk)
   variable idx,seq:integer:=0;
   variable seen,bg_seen:seen_array:=(others=>false);
   variable packet:packet_array;
   variable expected:std_logic_vector(7 downto 0);
   variable is_bg:boolean;
  begin if rising_edge(clk) then
   if score='0' then
    counts(n)<=0;bg_counts(n)<=0;idx:=0;seen:=(others=>false);bg_seen:=(others=>false);
   elsif tv(n)='1' then
    assert idx<1526 report "Output frame too long" severity failure;
    if idx<8 then
     if idx<7 then expected:=x"55";else expected:=x"D5";end if;
     assert td(8*n+7 downto 8*n)=expected report "Preamble mismatch" severity failure;
    else packet(idx-8):=td(8*n+7 downto 8*n);end if;
    idx:=idx+1;
   elsif idx>0 then
    assert idx>=72 report "Output truncation" severity failure;
    seq:=to_integer(unsigned(packet(14)));
    is_bg:=packet(0)=x"FF" and packet(12)=x"88" and packet(13)=x"B6";
    if is_bg then
     assert BACKGROUND and n/=0 report "Unexpected broadcast output/reflection" severity failure;
     assert idx=72 and seq<6 report "Unexpected broadcast identity/length" severity failure;
     assert not bg_seen(seq) report "Duplicate broadcast detected" severity failure;
     assert seq=bg_counts(n) report "Missing/reordered broadcast detected" severity failure;
     for b in 0 to 63 loop
      assert packet(b)=bg_octet(seq,b) report "Broadcast payload/FCS mismatch" severity failure;
     end loop;
     bg_seen(seq):=true;bg_counts(n)<=bg_counts(n)+1;
    else
     assert seq<FRAMES report "Unexpected unicast identity" severity failure;
     assert not seen(seq) report "Duplicate sequence detected" severity failure;
     assert seq=counts(n) report "Missing/reordered sequence detected" severity failure;
     assert idx=frame_length((n+2) mod 3,seq)+8 report "Unexpected unicast length port="&integer'image(n)&" seq="&integer'image(seq)&" observed_body="&integer'image(idx-8)&" expected_body="&integer'image(frame_length((n+2) mod 3,seq))&" source_last="&integer'image(to_integer(unsigned(packet(11)))) severity failure;
     for b in 0 to frame_length((n+2) mod 3,seq)-1 loop
      assert packet(b)=octet((n+2) mod 3,seq,b) report "Asynchronous input payload/FCS mismatch" severity failure;
     end loop;
     seen(seq):=true;counts(n)<=counts(n)+1;
    end if;
    idx:=0;
   end if;
  end if;end process;
 end generate;
 process begin
  go<='0';score<='0';wait for 500 ns;rst<='0';wait for 100 us;
  score<='1';go<='1';wait until done="111";wait for 100 us;
  for n in 0 to 2 loop
   report "ASYNC counts port="&integer'image(n)&" received="&integer'image(counts(n))&" expected="&integer'image(FRAMES);
   report "BACKGROUND counts port="&integer'image(n)&" received="&integer'image(bg_counts(n));
   if BACKGROUND and n/=0 then
    assert bg_counts(n)=6 report "Missing broadcast frames" severity failure;
   else assert bg_counts(n)=0 report "Unexpected broadcast frames" severity failure;end if;
   assert counts(n)=FRAMES report "Independent RX clocks lost/duplicated frames" severity failure;
  end loop;
  assert cv='0' report "DisabledCPU received frame" severity failure;
  report "PASS mixed lengths phases unicast/broadcast order and payload/FCS";
  report "All tests completed.";wait;
 end process;
end;
