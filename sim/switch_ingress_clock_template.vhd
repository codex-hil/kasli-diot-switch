library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
entity switch_ingress_clock_tb is generic(IBUF_KBYTES:positive:=2;FRAMES:positive:=256;FAULT_DUP:boolean:=false);end;
architecture tb of switch_ingress_clock_tb is
 type frame_array is array(0 to 2) of std_logic_vector(12143 downto 0);
 constant fixtures:frame_array:=( @FRAMES@ );
 type crc_row is array(0 to 255) of std_logic_vector(31 downto 0);
 type crc_array is array(0 to 2) of crc_row;
 constant crcs:crc_array:=( @CRCS@ );
 type seen_array is array(0 to 255) of boolean;
 type ints is array(0 to 2) of integer;
 signal clk:std_logic:='0';signal rxclk:std_logic_vector(2 downto 0):=(others=>'0');
 signal txclk:std_logic_vector(2 downto 0);
 signal rst,go,score:std_logic:='1';signal done:std_logic_vector(2 downto 0):=(others=>'0');
 signal rd,td:std_logic_vector(23 downto 0):=(others=>'0');signal rv,tv:std_logic_vector(2 downto 0):=(others=>'0');
 signal counts:ints:=(others=>0);signal cv:std_logic;
 function octet(src,seq,idx:integer) return std_logic_vector is
 begin
 if idx=14 then return std_logic_vector(to_unsigned(seq,8));
 elsif idx>=1514 then return crcs(src)(seq)(31-8*(idx-1514) downto 24-8*(idx-1514));
 else return fixtures(src)(12143-8*idx downto 12136-8*idx);end if;
 end;
begin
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
  process begin wait for n*1 ns;loop wait for half_period;rxclk(n)<=not rxclk(n);end loop;end process;
  process
   procedure send(seq:integer) is begin
    for b in 0 to 1525 loop
     wait until falling_edge(rxclk(n));rv(n)<='1';
     if b<7 then rd(8*n+7 downto 8*n)<=x"55";
     elsif b=7 then rd(8*n+7 downto 8*n)<=x"D5";
     else rd(8*n+7 downto 8*n)<=octet(n,seq,b-8);end if;
    end loop;
    wait until falling_edge(rxclk(n));rv(n)<='0';
    for b in 0 to 10 loop wait until falling_edge(rxclk(n));end loop;
   end;
  begin
   wait until rst='0';for k in 0 to 100 loop wait until falling_edge(rxclk(n));end loop;
   report "WARMUP_BEGIN port="&integer'image(n)&" time="&time'image(now);
   send(255);report "WARMUP_DONE port="&integer'image(n)&" time="&time'image(now);wait until go='1';
   report "SCORE_BEGIN port="&integer'image(n)&" time="&time'image(now);
   for k in 1 to FRAMES loop
    if FAULT_DUP and n=0 and k=2 then send(0);else send(k-1);end if;
    if k mod 16=0 then report "INPUT_SENT port="&integer'image(n)&" frames="&integer'image(k)&" time="&time'image(now);end if;
   end loop;done(n)<='1';wait;
  end process;
  process(clk)
   variable idx,seq:integer:=0;variable seen:seen_array:=(others=>false);variable expected:std_logic_vector(7 downto 0);
  begin if rising_edge(clk) then
   if score='0' then counts(n)<=0;idx:=0;seq:=0;seen:=(others=>false);
   elsif tv(n)='1' then
    assert idx<1526 report "Output frame too long" severity failure;
    if idx=22 then
     seq:=to_integer(unsigned(td(8*n+7 downto 8*n)));
     assert seq<FRAMES report "Unexpected sequence identity" severity failure;
     assert not seen(seq) report "Duplicate sequence detected" severity failure;
     assert seq=counts(n) report "Missing/reordered sequence detected" severity failure;
    end if;
    if idx<7 then expected:=x"55";elsif idx=7 then expected:=x"D5";
    else expected:=octet((n+2) mod 3,seq,idx-8);end if;
    assert td(8*n+7 downto 8*n)=expected report "Asynchronous input payload/FCS mismatch" severity failure;
    idx:=idx+1;
   elsif idx>0 then
    assert idx=1526 report "Output truncation" severity failure;
    seen(seq):=true;counts(n)<=counts(n)+1;idx:=0;
   end if;
  end if;end process;
 end generate;
 process begin
  go<='0';score<='0';wait for 500 ns;rst<='0';wait for 100 us;
  score<='1';go<='1';wait until done="111";wait for 100 us;
  for n in 0 to 2 loop
   report "ASYNC counts port="&integer'image(n)&" received="&integer'image(counts(n))&" expected="&integer'image(FRAMES);
   assert counts(n)=FRAMES report "Independent RX clocks lost/duplicated frames" severity failure;
  end loop;
  assert cv='0' report "DisabledCPU received frame" severity failure;
  report "PASS tagged sequence order/duplicates and payload/FCS on all3outputs";
  report "All tests completed.";wait;
 end process;
end;
