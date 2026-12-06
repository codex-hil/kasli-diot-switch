library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
entity switch_mixed_ingress_tb is generic(KBYTES:positive:=2;BURST:boolean:=false;PHASE_NS:natural:=0);end;
architecture tb of switch_mixed_ingress_tb is
 type crcs is array(0 to 47) of std_logic_vector(31 downto 0);
 constant fcs:crcs:=(x"58EEFD8D",
x"707CEFC6",
x"DD6E4406",
x"0D7F8EB5",
x"DA362F3F",
x"07C38F2F",
x"3E4423AB",
x"5F463ED2",
x"DB065D4F",
x"051E1EA9",
x"44B69970",
x"2E4FB62D",
x"D592D624",
x"AEF6ADAC",
x"4AEF73AA",
x"F95CAFA0",
x"5B839DB2",
x"033A8E47",
x"E9252933",
x"4EB0490B",
x"10934499",
x"730B1FEF",
x"DC278C89",
x"8A8A63CE",
x"4907A2C6",
x"FBA1DCA2",
x"D8F9CD63",
x"5C1AFA3A",
x"33D2F6AA",
x"CFCD8FF4",
x"AFC47919",
x"4BF6A24E",
x"1E0C8072",
x"5AB9B97A",
x"9EBF233C",
x"A4547B85",
x"5F913BCC",
x"C97443AB",
x"19F9E20C",
x"36CCF00A",
x"DB45850B",
x"1882DA72",
x"A606139F",
x"26ACD34F",
x"A6FC8065",
x"AC31B372",
x"AE2EAD1A",
x"43F5DA00");
 function bodylength(seq:natural) return positive is begin if seq mod 4=1 then return 168;else return 1514;end if;end;
 function octet(src,seq,idx:natural) return std_logic_vector is
  variable n:natural;
 begin
  if idx>=bodylength(seq) then n:=idx-bodylength(seq);return fcs(16*src+seq)(31-8*n downto 24-8*n);end if;
  case idx is
   when 0|6=>n:=2;when 1|2|3|4|7|8|9|10=>n:=0;
   when 5=>n:=(src+1) mod 3+1;when 11=>n:=src+1;
   when 12=>n:=16#88#;when 13=>n:=16#B5#;when 14=>n:=seq;
   when others=>n:=(src*61+seq*17+idx) mod 256;
  end case;return std_logic_vector(to_unsigned(n,8));
 end;
 type nums is array(0 to 2) of natural;
 type packet_t is array(0 to 1517) of std_logic_vector(7 downto 0);
 type packets_t is array(0 to 2) of packet_t;
 type seen_t is array(0 to 2,0 to 15) of boolean;
 signal cc:std_logic:='0';signal rst:std_logic:='1';signal finished:boolean:=false;
 signal rc,tclocks,rv,tv,tr,done:std_logic_vector(2 downto 0):=(others=>'0');
 signal rxd,txd:std_logic_vector(23 downto 0):=(others=>'0');
 signal phase:natural:=0;signal counts:nums:=(others=>0);signal cv:std_logic;
 signal cy,st,we,ack,err:std_logic:='0';signal adr:std_logic_vector(17 downto 0):=(others=>'0');signal rd:std_logic_vector(31 downto 0);
 signal warmport:integer range -1 to 2:=-1;
 signal scorestart:boolean:=false;
 signal load_done:boolean:=false;
begin
 cc<=not cc after 4 ns when not finished else '0';tclocks<=(others=>cc);tr<=(others=>'1');
 u:entity work.switch_system generic map(P=>3,W=>8,IBUF_KBYTES=>KBYTES,DEFAULT_PORT_MASK=>x"00000007",EXTENDED_RX_DIAGNOSTICS=>true,FIRST_FAULT_DIAGNOSTICS=>true)
 port map(clk=>cc,rst=>rst,rx_clk=>rc,tx_clk=>tclocks,rx_enabled=>"111",tx_enabled=>"111",rx_data=>rxd,rx_valid=>rv,rx_error=>"000",
 tx_data=>txd,tx_valid=>tv,tx_ready=>tr,cpu_rx_data=>x"00",cpu_rx_valid=>'0',cpu_rx_last=>'0',cpu_rx_error=>'0',cpu_rx_ready=>open,
 cpu_tx_data=>open,cpu_tx_valid=>cv,cpu_tx_last=>open,cpu_tx_ready=>'1',wb_cyc=>cy,wb_stb=>st,wb_we=>we,wb_adr=>adr,wb_dat_w=>x"00000001",wb_sel=>"1111",wb_dat_r=>rd,wb_ack=>ack,wb_err=>err);
 sources:for src in 0 to 2 generate
 begin
  process begin wait for ((src*PHASE_NS) mod 8)*1 ns;while not finished loop wait for 4 ns;rc(src)<=not rc(src);end loop;wait;end process;
  process
   procedure idle(n:positive) is begin for k in 1 to n loop wait until falling_edge(rc(src));end loop;end;
   procedure send(seq:natural) is begin
    for b in 0 to bodylength(seq)+11 loop
     wait until falling_edge(rc(src));rv(src)<='1';
     if b<7 then rxd(8*src+7 downto 8*src)<=x"55";elsif b=7 then rxd(8*src+7 downto 8*src)<=x"D5";else rxd(8*src+7 downto 8*src)<=octet(src,seq,b-8);end if;
    end loop;
    wait until falling_edge(rc(src));rv(src)<='0';
   end;
   variable gap:positive;
  begin
   wait until warmport=src;send(0);
   wait until scorestart;idle(5);
   for seq in 0 to 15 loop
    send(seq);
    if BURST then gap:=11;else gap:=1562-(bodylength(seq)+12)-1;end if;idle(gap);
   end loop;done(src)<='1';wait;
  end process;
 end generate;
 process(cc)
  variable offsets:nums:=(others=>0);variable packets:packets_t;variable seen:seen_t:=(others=>(others=>false));variable seq,src:natural;
 begin if rising_edge(cc) and phase=1 then
  assert cv='0' report "Disabled CPU received traffic" severity failure;
  for portnum in 0 to 2 loop
   if tv(portnum)='1' then
    if offsets(portnum)<7 then assert txd(8*portnum+7 downto 8*portnum)=x"55" severity failure;
    elsif offsets(portnum)=7 then assert txd(8*portnum+7 downto 8*portnum)=x"D5" severity failure;
    else assert offsets(portnum)<1526 report "Overlong output" severity failure;packets(portnum)(offsets(portnum)-8):=txd(8*portnum+7 downto 8*portnum);end if;
    offsets(portnum):=offsets(portnum)+1;
   elsif offsets(portnum)>0 then
    assert offsets(portnum)>=72 report "Runt output" severity failure;
    src:=to_integer(unsigned(packets(portnum)(11)))-1;seq:=to_integer(unsigned(packets(portnum)(14)));
    assert src<3 and seq<16 and portnum=(src+1) mod 3 report "Wrong forwarding identity" severity failure;
    assert not seen(src,seq) report "Duplicate frame" severity failure;seen(src,seq):=true;
    assert offsets(portnum)=bodylength(seq)+12 report "Output frame length" severity failure;
    for b in 0 to bodylength(seq)+3 loop assert packets(portnum)(b)=octet(src,seq,b) report "Payload/FCS corruption" severity failure;end loop;
    counts(portnum)<=counts(portnum)+1;offsets(portnum):=0;
   end if;
  end loop;
 end if;end process;
 process
  procedure tick is begin wait until rising_edge(cc);wait for 1 ns;end;
  procedure cycles(n:positive) is begin for k in 1 to n loop tick;end loop;end;
  procedure wb(w:std_logic;a:natural) is variable seen:boolean:=false;begin
   adr<=std_logic_vector(to_unsigned(a,18));we<=w;cy<='1';st<='1';
   for k in 1 to 80 loop tick;if ack='1' then seen:=true;exit;end if;end loop;
   assert seen and err='0' report "CSR failure" severity failure;cy<='0';st<='0';tick;tick;
  end;
  variable ready:boolean;variable eof,overflow,crc,phy:natural;variable low,high:std_logic_vector(31 downto 0);
 begin
  cycles(20);rst<='0';cycles(300);
  for src in 0 to 2 loop warmport<=src;cycles(6000);end loop;warmport<=-1;
  phase<=1;scorestart<=true;wait until done="111";cycles(10000);
  for src in 0 to 2 loop
   wb('1',4096+32*src);ready:=false;
   for tries in 1 to 64 loop wb('0',4096+32*src);if rd(1 downto 0)="10" then ready:=true;exit;end if;end loop;
   assert ready and rd(2)='0' report "Snapshot failed/rejected" severity failure;
   wb('0',4096+32*src+4);eof:=to_integer(unsigned(rd));wb('0',4096+32*src+12);overflow:=to_integer(unsigned(rd));
   wb('0',4096+32*src+8);crc:=to_integer(unsigned(rd));wb('0',4096+32*src+6);phy:=to_integer(unsigned(rd));
   wb('0',4096+32*src+20);low:=rd;wb('0',4096+32*src+21);high:=rd;
   report "SWITCH src="&integer'image(src)&" rx="&integer'image(eof)&" overflow="&integer'image(overflow)&" crc="&integer'image(crc)&" phy="&integer'image(phy)&" first_free="&integer'image(to_integer(unsigned(low(15 downto 0))))&" first_pending="&integer'image(to_integer(unsigned(low(31 downto 16))))&" first_valid="&std_logic'image(high(31));
   assert eof=17 and crc=0 and phy=0 report "Input/CRC conservation" severity failure;
   assert overflow=0 and high=x"00000000" and low=x"00000000" report "Headroom rejection reproduced in full ingress" severity failure;
  end loop;
  for portnum in 0 to 2 loop assert counts(portnum)=16 report "Forwarding frame loss" severity failure;end loop;
  report "PASS full3switch mixed ingress CRC parser learning forwarding coherent diagnostics. All tests completed.";finished<=true;wait;
 end process;
 process begin wait for 800 us;assert finished report "Watchdog" severity failure;wait;end process;
end;
