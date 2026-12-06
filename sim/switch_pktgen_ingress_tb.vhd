library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
entity switch_pktgen_ingress_tb is generic(KBYTES:positive:=2;BURST:boolean:=false;PHASE_NS:natural:=0);end;
architecture tb of switch_pktgen_ingress_tb is
 type hdrs is array(0 to 47) of std_logic_vector(463 downto 0);
 constant headers:hdrs:=(x"00C08801F64400C08801F6400800450005DC000100004011E8E8C6120001C6120002BF69BF6805C80000BE9BE955000000010000000000000000",
x"00C08801F64400C08801F64008004500002E000200004011EE95C6120001C6120002BF69BF68001A0000BE9BE955000000020000000000000000",
x"00C08801F64400C08801F6400800450001F2000300004011ECD0C6120001C6120002BF69BF6801DE0000BE9BE955000000030000000000000000",
x"00C08801F64400C08801F6400800450005DC000400004011E8E5C6120001C6120002BF69BF6805C80000BE9BE955000000040000000000000000",
x"00C08801F64400C08801F6400800450005DC000500004011E8E4C6120001C6120002BF69BF6805C80000BE9BE955000000050000000000000000",
x"00C08801F64400C08801F64008004500002E000600004011EE91C6120001C6120002BF69BF68001A0000BE9BE955000000060000000000000000",
x"00C08801F64400C08801F6400800450001F2000700004011ECCCC6120001C6120002BF69BF6801DE0000BE9BE955000000070000000000000000",
x"00C08801F64400C08801F6400800450005DC000800004011E8E1C6120001C6120002BF69BF6805C80000BE9BE955000000080000000000000000",
x"00C08801F64400C08801F6400800450005DC000900004011E8E0C6120001C6120002BF69BF6805C80000BE9BE955000000090000000000000000",
x"00C08801F64400C08801F64008004500002E000A00004011EE8DC6120001C6120002BF69BF68001A0000BE9BE9550000000A0000000000000000",
x"00C08801F64400C08801F6400800450001F2000B00004011ECC8C6120001C6120002BF69BF6801DE0000BE9BE9550000000B0000000000000000",
x"00C08801F64400C08801F6400800450005DC000C00004011E8DDC6120001C6120002BF69BF6805C80000BE9BE9550000000C0000000000000000",
x"00C08801F64400C08801F6400800450005DC000D00004011E8DCC6120001C6120002BF69BF6805C80000BE9BE9550000000D0000000000000000",
x"00C08801F64400C08801F64008004500002E000E00004011EE89C6120001C6120002BF69BF68001A0000BE9BE9550000000E0000000000000000",
x"00C08801F64400C08801F6400800450001F2000F00004011ECC4C6120001C6120002BF69BF6801DE0000BE9BE9550000000F0000000000000000",
x"00C08801F64400C08801F6400800450005DC001000004011E8D9C6120001C6120002BF69BF6805C80000BE9BE955000000100000000000000000",
x"00C08801F64200C08801F6440800450005DC000100004011E8E8C6120001C6120002BF69BF6805C80000BE9BE955000000010000000000000000",
x"00C08801F64200C08801F64408004500002E000200004011EE95C6120001C6120002BF69BF68001A0000BE9BE955000000020000000000000000",
x"00C08801F64200C08801F6440800450001F2000300004011ECD0C6120001C6120002BF69BF6801DE0000BE9BE955000000030000000000000000",
x"00C08801F64200C08801F6440800450005DC000400004011E8E5C6120001C6120002BF69BF6805C80000BE9BE955000000040000000000000000",
x"00C08801F64200C08801F6440800450005DC000500004011E8E4C6120001C6120002BF69BF6805C80000BE9BE955000000050000000000000000",
x"00C08801F64200C08801F64408004500002E000600004011EE91C6120001C6120002BF69BF68001A0000BE9BE955000000060000000000000000",
x"00C08801F64200C08801F6440800450001F2000700004011ECCCC6120001C6120002BF69BF6801DE0000BE9BE955000000070000000000000000",
x"00C08801F64200C08801F6440800450005DC000800004011E8E1C6120001C6120002BF69BF6805C80000BE9BE955000000080000000000000000",
x"00C08801F64200C08801F6440800450005DC000900004011E8E0C6120001C6120002BF69BF6805C80000BE9BE955000000090000000000000000",
x"00C08801F64200C08801F64408004500002E000A00004011EE8DC6120001C6120002BF69BF68001A0000BE9BE9550000000A0000000000000000",
x"00C08801F64200C08801F6440800450001F2000B00004011ECC8C6120001C6120002BF69BF6801DE0000BE9BE9550000000B0000000000000000",
x"00C08801F64200C08801F6440800450005DC000C00004011E8DDC6120001C6120002BF69BF6805C80000BE9BE9550000000C0000000000000000",
x"00C08801F64200C08801F6440800450005DC000D00004011E8DCC6120001C6120002BF69BF6805C80000BE9BE9550000000D0000000000000000",
x"00C08801F64200C08801F64408004500002E000E00004011EE89C6120001C6120002BF69BF68001A0000BE9BE9550000000E0000000000000000",
x"00C08801F64200C08801F6440800450001F2000F00004011ECC4C6120001C6120002BF69BF6801DE0000BE9BE9550000000F0000000000000000",
x"00C08801F64200C08801F6440800450005DC001000004011E8D9C6120001C6120002BF69BF6805C80000BE9BE955000000100000000000000000",
x"00C08801F64000C08801F6420800450005DC000100004011E8E8C6120001C6120002BF69BF6805C80000BE9BE955000000010000000000000000",
x"00C08801F64000C08801F64208004500002E000200004011EE95C6120001C6120002BF69BF68001A0000BE9BE955000000020000000000000000",
x"00C08801F64000C08801F6420800450001F2000300004011ECD0C6120001C6120002BF69BF6801DE0000BE9BE955000000030000000000000000",
x"00C08801F64000C08801F6420800450005DC000400004011E8E5C6120001C6120002BF69BF6805C80000BE9BE955000000040000000000000000",
x"00C08801F64000C08801F6420800450005DC000500004011E8E4C6120001C6120002BF69BF6805C80000BE9BE955000000050000000000000000",
x"00C08801F64000C08801F64208004500002E000600004011EE91C6120001C6120002BF69BF68001A0000BE9BE955000000060000000000000000",
x"00C08801F64000C08801F6420800450001F2000700004011ECCCC6120001C6120002BF69BF6801DE0000BE9BE955000000070000000000000000",
x"00C08801F64000C08801F6420800450005DC000800004011E8E1C6120001C6120002BF69BF6805C80000BE9BE955000000080000000000000000",
x"00C08801F64000C08801F6420800450005DC000900004011E8E0C6120001C6120002BF69BF6805C80000BE9BE955000000090000000000000000",
x"00C08801F64000C08801F64208004500002E000A00004011EE8DC6120001C6120002BF69BF68001A0000BE9BE9550000000A0000000000000000",
x"00C08801F64000C08801F6420800450001F2000B00004011ECC8C6120001C6120002BF69BF6801DE0000BE9BE9550000000B0000000000000000",
x"00C08801F64000C08801F6420800450005DC000C00004011E8DDC6120001C6120002BF69BF6805C80000BE9BE9550000000C0000000000000000",
x"00C08801F64000C08801F6420800450005DC000D00004011E8DCC6120001C6120002BF69BF6805C80000BE9BE9550000000D0000000000000000",
x"00C08801F64000C08801F64208004500002E000E00004011EE89C6120001C6120002BF69BF68001A0000BE9BE9550000000E0000000000000000",
x"00C08801F64000C08801F6420800450001F2000F00004011ECC4C6120001C6120002BF69BF6801DE0000BE9BE9550000000F0000000000000000",
x"00C08801F64000C08801F6420800450005DC001000004011E8D9C6120001C6120002BF69BF6805C80000BE9BE955000000100000000000000000");
 type crcs is array(0 to 47) of std_logic_vector(31 downto 0);
 constant fcs:crcs:=(x"487BA606",
x"4E5DD9F2",
x"04959E66",
x"AC2A7744",
x"B6C73489",
x"DDBFD5FC",
x"11D37695",
x"7763A635",
x"2F77A20C",
x"2DDE91A7",
x"223FEDF4",
x"4942AC78",
x"B6B4A76C",
x"DA2C2AB4",
x"19F61F2F",
x"41C6578D",
x"9771AC84",
x"13F3FA65",
x"FAFB0A90",
x"9D5B862F",
x"3025E5CF",
x"BD92A1AE",
x"E2368FAB",
x"F1B8164B",
x"1590288D",
x"7070B230",
x"E2294B47",
x"5A89309E",
x"7193588A",
x"DE11E9FB",
x"4E0B42C8",
x"F2B0CB59",
x"D0668293",
x"92167B17",
x"FCFBC746",
x"0B331A4F",
x"9506FE0A",
x"6D6E19CC",
x"2ACA35CC",
x"0DC3438A",
x"0D3171E3",
x"C4974615",
x"0A9A8E8D",
x"2AFEC834",
x"48A8DC52",
x"0EED5199",
x"F9E80548",
x"50E7734D");
 function bodylength(seq:natural) return positive is begin if seq mod 4=1 then return 60;elsif seq mod 4=2 then return 512;else return 1514;end if;end;
 function octet(src,seq,idx:natural) return std_logic_vector is
  variable n:natural;
 begin
  if idx>=bodylength(seq) then n:=idx-bodylength(seq);return fcs(16*src+seq)(31-8*n downto 24-8*n);end if;
  if idx<58 then return headers(16*src+seq)(463-8*idx downto 456-8*idx);end if;
  return std_logic_vector(to_unsigned((src*61+seq*17+idx) mod 256,8));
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
    case packets(portnum)(11) is
     when x"40"=>src:=0;when x"44"=>src:=1;when x"42"=>src:=2;
     when others=>assert false report "Unknown NIC source MAC" severity failure;
    end case;
    seq:=to_integer(unsigned(packets(portnum)(49)))-1;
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
  report "PASS full3switch pktgen IPv4 UDP CRC parser learning forwarding coherent diagnostics. All tests completed.";finished<=true;wait;
 end process;
 process begin wait for 800 us;assert finished report "Watchdog" severity failure;wait;end process;
end;
