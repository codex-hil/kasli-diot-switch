library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
entity flood_overload_tb is generic(P:positive:=2;W:positive:=16;FLOOD_ONLY:boolean:=true;STALL_CPU:boolean:=false);end;
architecture tb of flood_overload_tb is
 type frame_array is array(natural range<>) of std_logic_vector(511 downto 0);
 constant frames:frame_array(0 to 19):=(
x"02000000000102000000000288B5000112233445566778899AABBCCDDEEF00112233445566778899AABBCCDDEEFF102132435465768798A9BACBDCED863E6010",
x"02000000000102000000000288B5010112233445566778899AABBCCDDEEF00112233445566778899AABBCCDDEEFF102132435465768798A9BACBDCED15A5A96F",
x"02000000000102000000000288B5020112233445566778899AABBCCDDEEF00112233445566778899AABBCCDDEEFF102132435465768798A9BACBDCEDA009F3EF",
x"02000000000102000000000288B5030112233445566778899AABBCCDDEEF00112233445566778899AABBCCDDEEFF102132435465768798A9BACBDCED33923A90",
x"02000000000102000000000288B5040112233445566778899AABBCCDDEEF00112233445566778899AABBCCDDEEFF102132435465768798A9BACBDCED8B563734",
x"02000000000102000000000288B5050112233445566778899AABBCCDDEEF00112233445566778899AABBCCDDEEFF102132435465768798A9BACBDCED18CDFE4B",
x"02000000000102000000000288B5060112233445566778899AABBCCDDEEF00112233445566778899AABBCCDDEEFF102132435465768798A9BACBDCEDAD61A4CB",
x"02000000000102000000000288B5070112233445566778899AABBCCDDEEF00112233445566778899AABBCCDDEEFF102132435465768798A9BACBDCED3EFA6DB4",
x"02000000000102000000000288B5080112233445566778899AABBCCDDEEF00112233445566778899AABBCCDDEEFF102132435465768798A9BACBDCED9CEECE58",
x"02000000000102000000000288B5090112233445566778899AABBCCDDEEF00112233445566778899AABBCCDDEEFF102132435465768798A9BACBDCED0F750727",
x"02000000000102000000000288B50A0112233445566778899AABBCCDDEEF00112233445566778899AABBCCDDEEFF102132435465768798A9BACBDCEDBAD95DA7",
x"02000000000102000000000288B50B0112233445566778899AABBCCDDEEF00112233445566778899AABBCCDDEEFF102132435465768798A9BACBDCED294294D8",
x"02000000000102000000000288B50C0112233445566778899AABBCCDDEEF00112233445566778899AABBCCDDEEFF102132435465768798A9BACBDCED9186997C",
x"02000000000102000000000288B50D0112233445566778899AABBCCDDEEF00112233445566778899AABBCCDDEEFF102132435465768798A9BACBDCED021D5003",
x"02000000000102000000000288B50E0112233445566778899AABBCCDDEEF00112233445566778899AABBCCDDEEFF102132435465768798A9BACBDCEDB7B10A83",
x"02000000000102000000000288B50F0112233445566778899AABBCCDDEEF00112233445566778899AABBCCDDEEFF102132435465768798A9BACBDCED242AC3FC",
x"02000000000102000000000288B5100112233445566778899AABBCCDDEEF00112233445566778899AABBCCDDEEFF102132435465768798A9BACBDCEDB29E3D81",
x"02000000000102000000000288B5110112233445566778899AABBCCDDEEF00112233445566778899AABBCCDDEEFF102132435465768798A9BACBDCED2105F4FE",
x"02000000000102000000000288B5120112233445566778899AABBCCDDEEF00112233445566778899AABBCCDDEEFF102132435465768798A9BACBDCED94A9AE7E",
x"02000000000102000000000288B5130112233445566778899AABBCCDDEEF00112233445566778899AABBCCDDEEFF102132435465768798A9BACBDCED07326701");

 function octet(seq,idx:integer) return std_logic_vector is
 begin return frames(seq)(511-8*idx downto 504-8*idx);end;
 type ints is array(natural range<>) of integer;
 type packet_t is array(0 to 63) of std_logic_vector(7 downto 0);
 type packets_t is array(0 to P-1) of packet_t;
 type seen_t is array(0 to P-1,0 to 19) of boolean;
 signal clk:std_logic:='0';signal rst:std_logic:='1';signal clocks:std_logic_vector(P-1 downto 0);
 signal rxd,txd:std_logic_vector(8*P-1 downto 0):=(others=>'0');
 signal rv:std_logic_vector(P-1 downto 0):=(others=>'0');signal tv,tr:std_logic_vector(P-1 downto 0);
 signal phase:integer:=0;signal counts:ints(0 to P-1):=(others=>0);signal cc:integer:=0;
 signal cr,cv,clast:std_logic;signal cd:std_logic_vector(7 downto 0);
 signal cyc,stb,we,ack,err:std_logic:='0';
 signal adr:std_logic_vector(17 downto 0):=(others=>'0');signal dout:std_logic_vector(31 downto 0);
 signal stalled:std_logic:='1';
begin
 clk<=not clk after 4 ns;clocks<=(others=>clk);
 assert FLOOD_ONLY report "This test requires FLOOD_ONLY" severity failure;
 cr<=not stalled when STALL_CPU else '1';
 tr(0)<=not stalled;g:for i in 1 to P-1 generate tr(i)<='1';end generate;
 u:entity work.switch_system generic map(P=>P,W=>W,FLOOD_ONLY=>FLOOD_ONLY)
 port map(clk=>clk,rst=>rst,rx_clk=>clocks,tx_clk=>clocks,rx_enabled=>(others=>'1'),tx_enabled=>(others=>'1'),
 rx_data=>rxd,rx_valid=>rv,rx_error=>(others=>'0'),tx_data=>txd,tx_valid=>tv,tx_ready=>tr,
 cpu_rx_data=>x"00",cpu_rx_valid=>'0',cpu_rx_last=>'0',cpu_rx_error=>'0',cpu_rx_ready=>open,
 cpu_tx_data=>cd,cpu_tx_valid=>cv,cpu_tx_last=>clast,cpu_tx_ready=>cr,
 wb_cyc=>cyc,wb_stb=>stb,wb_we=>we,wb_adr=>adr,wb_dat_w=>x"00000000",wb_sel=>"1111",wb_dat_r=>dout,wb_ack=>ack,wb_err=>err);
 monitor:process(clk)
 variable previous:integer:=0;variable idx:ints(0 to P-1):=(others=>0);
 variable packet:packets_t;variable seen:seen_t:=(others=>(others=>false));variable seq,ci:integer:=0;
 variable cp:packet_t;
 variable host_stall,wire_stall:boolean:=false;
 variable prev_host,prev_wire:std_logic_vector(7 downto 0):=x"00";
 variable prev_last:std_logic:='0';
 type cseen_t is array(0 to 19) of boolean;variable cseen:cseen_t:=(others=>false);
 begin if rising_edge(clk) then
 if rst='1' or phase/=previous then counts<=(others=>0);cc<=0;idx:=(others=>0);ci:=0;cseen:=(others=>false);seen:=(others=>(others=>false));
 elsif phase>0 then
 if host_stall then assert cv='1' and cd=prev_host and clast=prev_last report "Host changed a stalled transfer" severity failure;end if;
 if wire_stall then assert tv(0)='1' and txd(7 downto 0)=prev_wire report "Physical byte changed while PCS was not ready" severity failure;end if;
 host_stall:=cv='1' and cr='0';wire_stall:=tv(0)='1' and tr(0)='0';
 prev_host:=cd;prev_last:=clast;prev_wire:=txd(7 downto 0);
 for i in 0 to P-1 loop
  if tv(i)='1' and tr(i)='1' then
   assert i/=1 report "Flooding reflected a frame to its ingress" severity failure;
   if idx(i)<7 then assert txd(8*i+7 downto 8*i)=x"55" severity failure;
   elsif idx(i)=7 then assert txd(8*i+7 downto 8*i)=x"D5" severity failure;
   else
    assert idx(i)<72 report "Flooded frame too long" severity failure;
    packet(i)(idx(i)-8):=txd(8*i+7 downto 8*i);
   end if;idx(i):=idx(i)+1;
  elsif tv(i)='0' and idx(i)>0 then
   assert idx(i)=72 report "Flooded frame truncated" severity failure;
   seq:=to_integer(unsigned(packet(i)(14)));
   assert seq<20 and not seen(i,seq) report "Flooding duplicated/changed packet sequence" severity failure;seen(i,seq):=true;
   for b in 0 to 63 loop assert packet(i)(b)=octet(seq,b) report "Flooding corrupted a frame/FCS" severity failure;end loop;
   idx(i):=0;counts(i)<=counts(i)+1;
  end if;
 end loop;
 if cv='1' and cr='1' then
  assert ci<60 report "CPU FCS removal failed" severity failure;cp(ci):=cd;
  if clast='1' then
   assert ci=59 report "CPU packet length invalid" severity failure;
   seq:=to_integer(unsigned(cp(14)));
   assert seq<20 and not cseen(seq) report "Host duplicated packet" severity failure;cseen(seq):=true;
   if not STALL_CPU or phase=2 then assert seq=cc report "Host reordered packet" severity failure;end if;
   for b in 0 to 59 loop assert cp(b)=octet(seq,b) report "CPU stream lost/reordered frames during egress congestion" severity failure;end loop;
   cc<=cc+1;ci:=0;
  else ci:=ci+1;end if;
 end if;
 end if;previous:=phase;end if;end process;
 stimulus:process
 procedure tick is begin wait until rising_edge(clk);wait for 1 ns;end;
 procedure transmit(seq:integer) is
 begin
 for b in 0 to 71 loop
  rv(1)<='1';
  if b<7 then rxd(15 downto 8)<=x"55";
  elsif b=7 then rxd(15 downto 8)<=x"D5";
  else rxd(15 downto 8)<=octet(seq,b-8);end if;tick;
 end loop;rv(1)<='0';for b in 0 to 11 loop tick;end loop;
 end;
 procedure wb(write_op:std_logic;address:integer) is
 variable finished:boolean:=false;
 begin adr<=std_logic_vector(to_unsigned(address,18));we<=write_op;cyc<='1';stb<='1';
 for step in 0 to 63 loop tick;if ack='1' then finished:=true;exit;end if;end loop;
 assert finished and err='0' report "Statistics transaction failed" severity failure;
 cyc<='0';stb<='0';tick;tick;
 end;
 variable received:integer;
 begin
 for i in 0 to 15 loop tick;end loop;rst<='0';for i in 0 to 255 loop tick;end loop;
 phase<=1;tick;tick;for seq in 0 to 19 loop transmit(seq);end loop;
 stalled<='0';for step in 0 to 5999 loop tick;end loop;
 received:=counts(0);
 assert received>0 and received<20 report "Expected bounded queue drops absent" severity failure;
 assert counts(1)=0 report "Reflected frame to ingress" severity failure;
 if STALL_CPU then assert cc>0 and cc<20 report "Host queue was not bounded" severity failure;
 else assert cc=20 report "Blocked egress stalled host" severity failure;end if;
 for i in 2 to P-1 loop assert counts(i)=20 report "Blocked egress stalled unrelated physical output" severity failure;end loop;
 wb('1',1024);for step in 0 to 127 loop tick;end loop;wb('0',1030);
 assert to_integer(unsigned(dout(23 downto 16)))=20-received report "Overflow counter does not conserve frame count" severity failure;
 wb('0',1024+16*P+6);
 assert to_integer(unsigned(dout(23 downto 16)))=20-cc report "Host overflow counter does not conserve frames" severity failure;
 report "PASS FLOOD_ONLY queue conservation: received="&integer'image(received)&" dropped="&integer'image(20-received)&" host="&integer'image(cc);
 phase<=2;tick;tick;for seq in 0 to 15 loop transmit(seq);end loop;
 for step in 0 to 2499 loop tick;end loop;
 assert cc=16 and counts(1)=0 report "Host failed to recover" severity failure;
 for i in 0 to P-1 loop if i/=1 then assert counts(i)=16 report "Flooded output failed to recover" severity failure;end if;end loop;
 report "All tests completed.";wait;
 end process;
end;
