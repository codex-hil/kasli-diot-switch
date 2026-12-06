library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
entity fifo_first_fault_tb is generic(MODE:natural:=0);end;
architecture tb of fifo_first_fault_tb is
 function pkt_limit return positive is begin if MODE=1 then return 128;else return 1536;end if;end;
 signal clk:std_logic:='0';signal rst:std_logic:='1';
 signal wr,last,revert,released,paused,ov,valid,olast,recovery:std_logic:='0';
 signal data:std_logic_vector(7 downto 0):=(others=>'0');signal od:std_logic_vector(63 downto 0);
 signal nlast:integer range 0 to 8;signal cause:std_logic_vector(2 downto 0);
 signal fault:std_logic_vector(63 downto 0);signal pct:unsigned(7 downto 0);signal drops,received:integer:=0;
begin
 clk<=not clk after 4 ns;paused<=not released;
 u:entity work.fifo_packet generic map(INPUT_BYTES=>1,OUTPUT_BYTES=>8,BUFFER_KBYTES=>2,MAX_PACKETS=>16,MAX_PKT_BYTES=>pkt_limit)
 port map(in_clk=>clk,in_data=>data,in_last_commit=>last,in_last_revert=>revert,in_write=>wr,
 in_reset=>open,in_overflow=>ov,in_reject_cause=>cause,in_first_fault=>fault,
 in_hfull=>open,in_qfull=>open,in_pct_full=>pct,out_clk=>clk,out_data=>od,out_nlast=>nlast,
 out_pkt_meta=>open,out_last=>olast,out_valid=>valid,out_ready=>'1',out_reset=>open,
 out_overflow=>open,out_hfull=>open,out_qfull=>open,out_pause=>paused,reset_p=>rst);
 process(clk)
  variable offset,length:integer:=0;
 begin if rising_edge(clk) then
  if rst='1' then drops<=0;received<=0;offset:=0;
  else
   assert (ov='1')=(cause/="000") report "Cause/overflow mismatch" severity failure;
   if ov='1' then
    drops<=drops+1;
    if MODE=3 then assert cause="010" report "Metadata control cause" severity failure;
    else assert cause="001" report "Data control cause" severity failure;end if;
    if MODE=6 then
     assert pct<64 report "Credits did not return before sticky rejection" severity failure;
     report "COMMIT_CREDITS percent_full="&integer'image(to_integer(pct));
    end if;
   end if;
   if valid='1' then
    length:=8;if olast='1' then length:=nlast;end if;
    for k in 0 to length-1 loop
     assert od(63-8*k downto 56-8*k)=std_logic_vector(to_unsigned((offset+k) mod 256,8)) report "Accepted payload corruption" severity failure;
    end loop;
    offset:=offset+length;
    if olast='1' then
     if recovery='1' or MODE=3 or MODE=5 then length:=64;
     elsif (MODE=4 or MODE=7) and received=1 then length:=1024;else length:=1518;end if;
     assert offset=length report "Accepted frame length" severity failure;
     received<=received+1;offset:=0;
    end if;
   end if;
  end if;
 end if;end process;
 process
  variable first_data:boolean;
 begin
  wait until rising_edge(clk);
  first_data:=rst='0' and ov='1' and cause(0)='1' and drops=0;
  if first_data then assert fault(63)='0' report "Fault published before live counters" severity failure;end if;
  wait for 1 ns;
  if first_data then assert fault(63)='1' and drops>0 report "Fault/live counter edge mismatch" severity failure;end if;
  if rst='0' and fault(63)='1' then assert drops>0 report "Fault with zero live count" severity failure;end if;
 end process;
 process
  variable saved:std_logic_vector(63 downto 0);
  procedure cycles(n:positive) is begin for k in 1 to n loop wait until falling_edge(clk);end loop;end;
  procedure send(bytes:positive;abort_frame:boolean:=false;return_credits:boolean:=false) is begin
   for b in 0 to bytes-1 loop
    wait until falling_edge(clk);wr<='1';data<=std_logic_vector(to_unsigned(b mod 256,8));
    if return_credits and b=600 then released<='1';end if;
    if b=bytes-1 then if abort_frame then revert<='1';else last<='1';end if;end if;
   end loop;
   wait until falling_edge(clk);wr<='0';last<='0';revert<='0';cycles(20);
  end;
  procedure check_headroom is begin
   assert fault(63)='1' and fault(49)='1' and fault(48)='0' report "Missing first headroom decision" severity failure;
   assert fault(50)='0' and fault(51)='1' and fault(52)='0' and fault(54)='0' and fault(55)='0' report "Wrong first-state flags" severity failure;
   assert unsigned(fault(31 downto 16))+unsigned(fault(47 downto 32))>unsigned(fault(15 downto 0)) report "Recorded headroom not unsafe" severity failure;
   assert unsigned(fault(31 downto 16))<190 report "Captured final state instead of first unsafe state" severity failure;
  end;
 begin
  assert MODE<=7 severity failure;cycles(20);rst<='0';cycles(50);
  if MODE=1 then
   send(192);assert drops=1 and fault(63)='1' and fault(48)='1' and fault(49)='0' and fault(50)='0' severity failure;
   assert unsigned(fault(31 downto 16))>16 and unsigned(fault(31 downto 16))<24 severity failure;
  elsif MODE=3 then
   for k in 1 to 20 loop send(64);end loop;
   assert drops=5 and fault=x"0000000000000000" report "Metadata-only published data fault" severity failure;
  elsif MODE=5 then
   send(64);send(64);assert drops=0 and fault=x"0000000000000000" severity failure;
  else
   send(1518);send(1518,MODE=2 or MODE=7,MODE=6);
   if MODE=2 or MODE=7 then assert drops=0 and fault=x"0000000000000000" report "Reverted provisional data fault was published" severity failure;
   else assert drops=1 severity failure;check_headroom;end if;
  end if;
  report "FIRST_FAULT mode="&integer'image(MODE)&" free="&integer'image(to_integer(unsigned(fault(15 downto 0))))&" pending="&integer'image(to_integer(unsigned(fault(31 downto 16))))&" allocating="&integer'image(to_integer(unsigned(fault(47 downto 32))))&" size="&std_logic'image(fault(48))&" headroom="&std_logic'image(fault(49))&" valid="&std_logic'image(fault(63));
  released<='1';cycles(1000);
  if MODE=4 or MODE=7 then
   saved:=fault;released<='0';cycles(20);send(1024);send(1024);
   if MODE=4 then
    assert drops=2 and fault=saved report "Later rejection overwrote first fault" severity failure;
   else
    assert drops=1 report "Revert-followup reject count" severity failure;check_headroom;
    assert unsigned(fault(15 downto 0))>66 and unsigned(fault(31 downto 16))>67 report "Reverted provisional state leaked into later fault" severity failure;
   end if;
   released<='1';cycles(1000);
  end if;
  if MODE=1 then assert received=0 severity failure;
  elsif MODE=3 then assert received=15 severity failure;
  elsif MODE=4 or MODE=5 or MODE=7 then assert received=2 severity failure;
  else assert received=1 severity failure;end if;
  saved:=fault;cycles(100);assert fault=saved report "Snapshot changed without reset" severity failure;
  recovery<='1';rst<='1';cycles(30);rst<='0';cycles(50);
  assert fault=x"0000000000000000" and drops=0 and received=0 report "Fault reset clear" severity failure;
  send(64);cycles(200);assert received=1 and drops=0 and fault=x"0000000000000000" report "Post-reset recovery" severity failure;
  report "PASS first unsafe state qualification payload reset recovery";
  report "All tests completed.";wait;
 end process;
end;
