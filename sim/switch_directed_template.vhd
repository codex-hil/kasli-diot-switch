library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity switch_directed_tb is generic(P:positive:=2;W:positive:=16;FLOOD_ONLY:boolean:=false);end;
architecture tb of switch_directed_tb is
 type bytes_t is array(natural range<>) of std_logic_vector(7 downto 0);
@CONSTANTS@
 function byte_at(id,idx:integer) return std_logic_vector is begin case id is
@CASES@
 when others=>return x"00";end case;end;
 function length_of(id:integer) return integer is begin case id is
@LENGTHS@
 when others=>return 0;end case;end;
 type integers_t is array(natural range<>) of integer;
 signal clk:std_logic:='0';signal rst:std_logic:='1';
 signal clocks:std_logic_vector(P-1 downto 0);
 signal enabled:std_logic_vector(P-1 downto 0):=(others=>'1');
 signal rxd,txd:std_logic_vector(8*P-1 downto 0):=(others=>'0');
 signal rv,re,tv,tr:std_logic_vector(P-1 downto 0):=(others=>'0');
 signal exp_mask:std_logic_vector(P-1 downto 0):=(others=>'0');
 signal exp_id:integer:=0;signal cpu_expected:std_logic:='0';
 signal counts:integers_t(0 to P-1):=(others=>0);signal cpu_count:integer:=0;
 signal cidata:std_logic_vector(7 downto 0):=x"00";
 signal civ,cil,cir:std_logic:='0';
 signal wcy,wst,wwe,wack,werr:std_logic:='0';
 signal wadr:std_logic_vector(17 downto 0):=(others=>'0');
 signal wwd,wrd:std_logic_vector(31 downto 0):=(others=>'0');
 signal cdata:std_logic_vector(7 downto 0);signal cv,clast:std_logic;
begin
 clk<=not clk after 4 ns;clocks<=(others=>clk);tr<=(others=>'1');
 u:entity work.switch_system generic map(P=>P,W=>W,FLOOD_ONLY=>FLOOD_ONLY)
 port map(clk=>clk,rst=>rst,rx_clk=>clocks,tx_clk=>clocks,
 rx_enabled=>enabled,tx_enabled=>enabled,rx_data=>rxd,rx_valid=>rv,rx_error=>re,
 tx_data=>txd,tx_valid=>tv,tx_ready=>tr,cpu_rx_data=>cidata,cpu_rx_valid=>civ,
 cpu_rx_last=>cil,cpu_rx_error=>'0',cpu_rx_ready=>cir,cpu_tx_data=>cdata,
 cpu_tx_valid=>cv,cpu_tx_last=>clast,cpu_tx_ready=>'1',
 wb_cyc=>wcy,wb_stb=>wst,wb_we=>wwe,wb_adr=>wadr,wb_dat_w=>wwd,
 wb_sel=>"1111",wb_dat_r=>wrd,wb_ack=>wack,wb_err=>werr);
 monitor:process(clk)
 variable idx:integers_t(0 to P-1):=(others=>0);variable ci:integer:=0;
 variable expected:std_logic_vector(7 downto 0);
 begin if rising_edge(clk) then
 if rst='1' then counts<=(others=>0);cpu_count<=0;idx:=(others=>0);ci:=0;
 else
 for portnum in 0 to P-1 loop
  if tv(portnum)='1' and tr(portnum)='1' then
   assert exp_mask(portnum)='1' report "Unexpected physical egress" severity failure;
   if idx(portnum)<7 then expected:=x"55";
   elsif idx(portnum)=7 then expected:=x"D5";
   else
    assert idx(portnum)<length_of(exp_id)+8 report "Physical frame too long" severity failure;
    expected:=byte_at(exp_id,idx(portnum)-8);
   end if;
   assert txd(8*portnum+7 downto 8*portnum)=expected report "Physical frame byte mismatch" severity failure;
   idx(portnum):=idx(portnum)+1;
  elsif tv(portnum)='0' and idx(portnum)>0 then
   assert idx(portnum)=length_of(exp_id)+8 report "Physical frame length mismatch" severity failure;
   idx(portnum):=0;counts(portnum)<=counts(portnum)+1;
  end if;
 end loop;
 if cv='1' then
  assert cpu_expected='1' report "Unexpected host egress" severity failure;
  assert ci<length_of(exp_id)-4 report "CPU did not strip FCS" severity failure;
  assert cdata=byte_at(exp_id,ci) report "CPU payload mismatch" severity failure;
  if clast='1' then
   assert ci=length_of(exp_id)-5 report "CPU frame length mismatch" severity failure;
   ci:=0;cpu_count<=cpu_count+1;
  else ci:=ci+1;end if;
 end if;
 end if;end if;end process;
 stimulus:process
 procedure tick is begin wait until rising_edge(clk);wait for 1 ns;end;
 procedure inject(portnum,id:integer) is begin
  for b in 0 to 6 loop rxd(8*portnum+7 downto 8*portnum)<=x"55";rv(portnum)<='1';tick;end loop;
  rxd(8*portnum+7 downto 8*portnum)<=x"D5";tick;
  for b in 0 to length_of(id)-1 loop rxd(8*portnum+7 downto 8*portnum)<=byte_at(id,b);tick;end loop;
  rv(portnum)<='0';tick;
 end;
 procedure trial(portnum,id:integer;flood:boolean;drop:boolean:=false) is
 variable before:integers_t(0 to P-1);variable cb:integer;
 variable done:boolean;
 begin
 before:=counts;cb:=cpu_count;exp_id<=id;
 if (flood or FLOOD_ONLY) and not drop then exp_mask<=(others=>'1');exp_mask(portnum)<='0';cpu_expected<='1';
 elsif not drop then exp_mask<=(others=>'0');exp_mask(1-portnum)<='1';cpu_expected<='0';
 else exp_mask<=(others=>'0');cpu_expected<='0';end if;
 tick;inject(portnum,id);
 -- Bound the drain by20us; succeed only after every expected full frame arrived.
 for step in 0 to 2499 loop
  tick;done:=true;
  for i in 0 to P-1 loop
   if exp_mask(i)='1' then done:=done and counts(i)=before(i)+1;
   else done:=done and counts(i)=before(i);end if;
  end loop;
  if cpu_expected='1' then done:=done and cpu_count=cb+1;else done:=done and cpu_count=cb;end if;
  if done and step>32 and not drop then exit;end if;
 end loop;
 assert done report "Missing/dropped expected frame" severity failure;
 report "Directed case completed id="&integer'image(id);
 end;
 procedure from_cpu(id:integer) is
 variable before:integer;
 begin before:=counts(1);exp_id<=id;
 if FLOOD_ONLY then exp_mask<=(others=>'1');else exp_mask<=(others=>'0');exp_mask(1)<='1';end if;
 cpu_expected<='0';tick;
 for b in 0 to length_of(id)-5 loop
  cidata<=byte_at(id,b);civ<='1';
  if b=length_of(id)-5 then cil<='1';else cil<='0';end if;
  -- Sample READY before the active edge; hold VALID/data across stalls.
  loop wait until falling_edge(clk);exit when cir='1';end loop;tick;
 end loop;
 civ<='0';cil<='0';
 for step in 0 to 2499 loop tick;exit when counts(1)=before+1;end loop;
 assert counts(1)=before+1 report "CPU ingress failed" severity failure;
 for i in 0 to 31 loop tick;end loop;
 report "CPU ingress completed";
 end;
 procedure host_destination is
 variable before:integers_t(0 to P-1);variable cb:integer;variable done:boolean;
 begin before:=counts;cb:=cpu_count;exp_id<=1;exp_mask<=(others=>'0');cpu_expected<='1';tick;
 inject(1,1);
 for step in 0 to 2499 loop
  tick;done:=cpu_count=cb+1;
  for i in 0 to P-1 loop done:=done and counts(i)=before(i);end loop;
  exit when done and step>32;
 end loop;
 assert done report "Host-directed learned unicast was lost or leaked" severity failure;
 report "Host-directed learned unicast completed";
 end;
 procedure set_mask(value:integer) is
 variable done:boolean:=false;
 begin wadr<=std_logic_vector(to_unsigned(3072,18));wwd<=std_logic_vector(to_unsigned(value,32));
 wwe<='1';wcy<='1';wst<='1';
 for i in 0 to 63 loop tick;if wack='1' then done:=true;exit;end if;end loop;
 assert done and werr='0' report "Port-mask CSR write failed" severity failure;
 wcy<='0';wst<='0';for i in 0 to 31 loop tick;end loop;
 end;
 procedure masked_broadcast is
 variable before:integers_t(0 to P-1);variable cb:integer;variable done:boolean;
 begin before:=counts;cb:=cpu_count;exp_id<=4;cpu_expected<='1';exp_mask<=(others=>'1');exp_mask(0)<='0';exp_mask(1)<='0';tick;
 inject(0,4);
 for step in 0 to 2499 loop
  tick;done:=cpu_count=cb+1;
  for i in 0 to P-1 loop
   if i<2 then done:=done and counts(i)=before(i);else done:=done and counts(i)=before(i)+1;end if;
  end loop;exit when done and step>32;
 end loop;
 assert done report "Administrative mask lost or leaked a frame" severity failure;
 report "Administrative egress mask completed";
 end;
 procedure concurrent is
 variable before:integers_t(0 to P-1);variable cb,target:integer;variable done:boolean;
 begin before:=counts;cb:=cpu_count;exp_id<=4;exp_mask<=(others=>'1');cpu_expected<='1';tick;
 for b in 0 to length_of(4)+7 loop
  for i in 0 to 1 loop
   rv(i)<='1';
   if b<7 then rxd(8*i+7 downto 8*i)<=x"55";
   elsif b=7 then rxd(8*i+7 downto 8*i)<=x"D5";
   else rxd(8*i+7 downto 8*i)<=byte_at(4,b-8);end if;
  end loop;tick;
 end loop;rv<=(others=>'0');tick;
 for step in 0 to 2499 loop
  tick;done:=cpu_count=cb+2;
  for i in 0 to P-1 loop
   if i<2 then target:=1;else target:=2;end if;
   done:=done and counts(i)=before(i)+target;
  end loop;
  exit when done and step>32;
 end loop;
 assert done report "Concurrent ingress lost or duplicated frames" severity failure;
 report "Concurrent ingress completed";
 end;
 begin
 for i in 0 to 15 loop tick;end loop;rst<='0';
 for i in 0 to 255 loop tick;end loop;
 trial(0,0,true); -- unknown unicast, learnA;CPU receives FCS-free body
 trial(1,1,false); -- learned A destination;no CPU flooding
 trial(0,2,true); -- unknown destination
 trial(0,3,true); -- multicast
 trial(0,4,true); -- broadcast
 trial(0,5,false,true); -- bad FCS must not escape to any output
 trial(0,6,false); -- learned B,maximum1518-byte wire frame
 from_cpu(6); -- host injects body without FCS, hardware appends it
 if FLOOD_ONLY then trial(1,1,true);else host_destination;end if;
 concurrent; -- two simultaneous ingress frames contend for common outputs
 set_mask(2**(P+1)-1-2);masked_broadcast;
 trial(1,4,false,true); -- disabled ingress cannot inject into other ports
 set_mask(2**(P+1)-1);
 if FLOOD_ONLY then trial(0,7,true);else trial(0,7,false,true);end if;
 enabled(0)<='0';for i in 0 to 15 loop tick;end loop;
 trial(0,4,false,true); -- link-down ingress discarded
 enabled(0)<='1';for i in 0 to 15 loop tick;end loop;
 trial(0,4,true); -- recovery
 -- Reset while a frame is being received; incomplete packet must disappear.
 exp_mask<=(others=>'0');cpu_expected<='0';tick;
 for b in 0 to 27 loop
  rv(0)<='1';
  if b<7 then rxd(7 downto 0)<=x"55";
  elsif b=7 then rxd(7 downto 0)<=x"D5";
  else rxd(7 downto 0)<=byte_at(4,b-8);end if;tick;
 end loop;
 rst<='1';rv<=(others=>'0');for i in 0 to 15 loop tick;end loop;rst<='0';
 for i in 0 to 255 loop tick;end loop;
 trial(0,0,true); -- reset clears old packet state/FDB initialization
 report "All tests completed.";wait;
 end process;
end;
