library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
entity fifo_round_robin_service_tb is generic(P:positive:=3;KBYTES:positive:=2;BURST:boolean:=false;PHASE_NS:natural:=0);end;
architecture tb of fifo_round_robin_service_tb is
 constant N:positive:=16;
 type nat_array is array(natural range<>) of natural;
 type words is array(natural range<>) of std_logic_vector(63 downto 0);
 type tails is array(natural range<>) of integer range 0 to 8;
 signal cc:std_logic:='0';signal rst:std_logic:='1';signal finished:boolean:=false;
 signal ic,wr,last,ov,done:std_logic_vector(P-1 downto 0):=(others=>'0');
 signal v,ol,rd:std_logic_vector(P downto 0):=(others=>'0');
 signal data:std_logic_vector(8*P-1 downto 0):=(others=>'0');signal outputs,faults:words(0 to P-1);signal nl:tails(0 to P-1);
 signal drops,received,maxwait:nat_array(0 to P-1):=(others=>0);
 signal selected:integer range 0 to P;signal err,valid,final:std_logic;
 function length(id:natural) return positive is begin if id mod 4=1 then return 168;else return 1518;end if;end;
 function byte(p,id,offset:natural) return std_logic_vector is begin
  if offset=0 then return std_logic_vector(to_unsigned(id,8));elsif offset=1 then return std_logic_vector(to_unsigned(p,8));else return std_logic_vector(to_unsigned((id*17+p*61+offset) mod 256,8));end if;
 end;
begin
 v(P)<='0';ol(P)<='0'; -- Disabled logical CPU input, as in physical panel candidate.
 cc<=not cc after 4 ns when not finished else '0';
 arb:entity work.packet_round_robin generic map(INPUT_COUNT=>P+1,MAX_FRM_WORDS=>191)
 port map(in_last=>ol,in_valid=>v,in_ready=>rd,in_select=>selected,in_error=>err,out_last=>final,out_valid=>valid,out_ready=>'1',clk=>cc,reset_p=>rst);
 ports:for pnum in 0 to P-1 generate
  signal cause:std_logic_vector(2 downto 0);
 begin
  process begin wait for ((pnum*PHASE_NS) mod 8)*1 ns;while not finished loop wait for 4 ns;ic(pnum)<=not ic(pnum);end loop;wait;end process;
  u:entity work.fifo_packet generic map(INPUT_BYTES=>1,OUTPUT_BYTES=>8,BUFFER_KBYTES=>KBYTES,MAX_PACKETS=>16,MAX_PKT_BYTES=>1522)
   port map(in_clk=>ic(pnum),in_data=>data(8*pnum+7 downto 8*pnum),in_last_commit=>last(pnum),in_last_revert=>'0',in_write=>wr(pnum),
   in_reset=>open,in_overflow=>ov(pnum),in_reject_cause=>cause,in_first_fault=>faults(pnum),in_hfull=>open,in_qfull=>open,in_pct_full=>open,
   out_clk=>cc,out_data=>outputs(pnum),out_nlast=>nl(pnum),out_pkt_meta=>open,out_last=>ol(pnum),out_valid=>v(pnum),out_ready=>rd(pnum),out_reset=>open,out_overflow=>open,out_hfull=>open,out_qfull=>open,reset_p=>rst);
  process(ic(pnum)) begin if rising_edge(ic(pnum)) and rst='0' then
   if ov(pnum)='1' then assert cause="001" report "Unexpected non-data overflow" severity failure;drops(pnum)<=drops(pnum)+1;end if;
  end if;end process;
  process
   procedure cycles(n:positive) is begin for i in 1 to n loop wait until falling_edge(ic(pnum));end loop;end;
   variable gap:positive;
  begin
   wait until rst='0';cycles(60);
   for id in 0 to N-1 loop
    for b in 0 to length(id)-1 loop
     wait until falling_edge(ic(pnum));wr(pnum)<='1';data(8*pnum+7 downto 8*pnum)<=byte(pnum,id,b);
     if b=length(id)-1 then last(pnum)<='1';end if;
    end loop;
    wait until falling_edge(ic(pnum));wr(pnum)<='0';last(pnum)<='0';
    if BURST then gap:=19;else gap:=1562-length(id)-1;end if;cycles(gap);
   end loop;
   done(pnum)<='1';wait;
  end process;
 end generate;
 process(cc)
  variable offsets,waits:nat_array(0 to P-1):=(others=>0);variable ids:nat_array(0 to P-1):=(others=>0);
  type signed_array is array(natural range<>) of integer;
  variable previous:signed_array(0 to P-1):=(others=>-1);
  variable bytes:natural;
 begin if rising_edge(cc) and rst='0' then
  assert err='0' report "Arbiter input protocol violation" severity failure;
  for pnum in 0 to P-1 loop
   if v(pnum)='1' and rd(pnum)='0' then waits(pnum):=waits(pnum)+1;if waits(pnum)>maxwait(pnum) then maxwait(pnum)<=waits(pnum);end if;else waits(pnum):=0;end if;
   if v(pnum)='1' and rd(pnum)='1' then
    assert selected=pnum severity failure;
    if offsets(pnum)=0 then
     ids(pnum):=to_integer(unsigned(outputs(pnum)(63 downto 56)));
     assert ids(pnum)<N and integer(ids(pnum))>previous(pnum) report "Frame order/ID" severity failure;
    end if;
    bytes:=8;if ol(pnum)='1' then bytes:=nl(pnum);end if;
    for k in 0 to bytes-1 loop
     assert outputs(pnum)(63-8*k downto 56-8*k)=byte(pnum,ids(pnum),offsets(pnum)+k) report "Byte corruption" severity failure;
    end loop;
    offsets(pnum):=offsets(pnum)+bytes;
    if ol(pnum)='1' then assert offsets(pnum)=length(ids(pnum)) report "Frame length" severity failure;
     previous(pnum):=ids(pnum);offsets(pnum):=0;received(pnum)<=received(pnum)+1;
    end if;
   end if;
  end loop;
 end if;end process;
 process begin
  wait for 200 ns;wait until falling_edge(cc);rst<='0';
  wait until done=(done'range=>'1');wait for 30 us;
  for pnum in 0 to P-1 loop
   assert received(pnum)+drops(pnum)=N report "Frame conservation" severity failure;
   if P=3 then assert drops(pnum)=0 and faults(pnum)=x"0000000000000000" report "Unexpected loss in tested three-active-port patterns" severity failure;end if;
   report "SERVICE port="&integer'image(pnum)&" frames="&integer'image(received(pnum))&" drops="&integer'image(drops(pnum))&" maxwait_cycles="&integer'image(maxwait(pnum))&" fault_free="&integer'image(to_integer(unsigned(faults(pnum)(15 downto 0))))&" fault_pending="&integer'image(to_integer(unsigned(faults(pnum)(31 downto 16))))&" headroom="&std_logic'image(faults(pnum)(49));
  end loop;
  report "PASS realFIFO round-robin service payload order conservation. All tests completed.";finished<=true;wait;
 end process;
 process begin wait for 400 us;assert finished report "Watchdog" severity failure;wait;end process;
end;
