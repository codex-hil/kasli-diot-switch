library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
entity fifo_reject_cause_tb is generic(MODE:natural:=0);end;
architecture tb of fifo_reject_cause_tb is
 signal clk:std_logic:='0';signal rst:std_logic:='1';
 signal wr,last,revert,release_frames,paused,ov,valid,olast:std_logic:='0';
 signal data:std_logic_vector(7 downto 0):=(others=>'0');
 signal od:std_logic_vector(63 downto 0);signal nlast:integer range 0 to 8;
 signal cause:std_logic_vector(2 downto 0);signal drops,received:integer:=0;
begin
 clk<=not clk after 4 ns;paused<=not release_frames;
 u:entity work.fifo_packet generic map(INPUT_BYTES=>1,OUTPUT_BYTES=>8,BUFFER_KBYTES=>2,MAX_PACKETS=>16,MAX_PKT_BYTES=>1536)
 port map(in_clk=>clk,in_data=>data,in_last_commit=>last,in_last_revert=>revert,in_write=>wr,
 in_reset=>open,in_overflow=>ov,in_reject_cause=>cause,in_hfull=>open,in_qfull=>open,in_pct_full=>open,
 out_clk=>clk,out_data=>od,out_nlast=>nlast,out_pkt_meta=>open,out_last=>olast,out_valid=>valid,
 out_ready=>'1',out_reset=>open,out_overflow=>open,out_hfull=>open,out_qfull=>open,out_pause=>paused,reset_p=>rst);
 process(clk)
 begin if rising_edge(clk) then
  if rst='1' then drops<=0;received<=0;
  else
   assert (ov='1')=(cause/="000") report "Cause/overflow conservation" severity failure;
   if ov='1' then
    if MODE=0 then assert cause="001" report "Expected data-only" severity failure;
    elsif MODE=1 then assert cause="010" report "Expected metadata-only" severity failure;
    elsif MODE=2 then assert cause="100" report "Expected both" severity failure;
    else assert false report "Revert emitted overflow" severity failure;end if;
    drops<=drops+1;
   end if;
   if valid='1' and olast='1' then received<=received+1;end if;
  end if;
 end if;end process;
 process
  procedure cycles(n:positive) is begin for k in 1 to n loop wait until falling_edge(clk);end loop;end;
  procedure send(bytes:positive;abort_frame:boolean:=false) is begin
   for b in 0 to bytes-1 loop
    wait until falling_edge(clk);wr<='1';data<=std_logic_vector(to_unsigned(b mod 256,8));
    if b=bytes-1 then
     if abort_frame then revert<='1';else last<='1';end if;
    end if;
   end loop;
   wait until falling_edge(clk);wr<='0';last<='0';revert<='0';cycles(20);
  end;
 begin
  assert MODE<=3 report "Unsupported cause test mode" severity failure;
  cycles(20);rst<='0';cycles(50);
  if MODE=0 then send(1518);send(1518);
  elsif MODE=1 then for k in 1 to 20 loop send(64);end loop;
  elsif MODE=2 then for k in 1 to 15 loop send(128);end loop;send(256);
  else send(1518,true);send(64,true);end if;
  cycles(50);
  if MODE=0 or MODE=2 then assert drops=1 severity failure;
  elsif MODE=1 then assert drops=5 severity failure;
  else assert drops=0 severity failure;end if;
  release_frames<='1';cycles(2000);
  if MODE=0 then assert received=1 severity failure;
  elsif MODE=1 or MODE=2 then assert received=15 severity failure;
  else assert received=0 severity failure;end if;
  rst<='1';cycles(30);rst<='0';cycles(50);
  assert cause="000" and drops=0 and received=0 report "Reset did not clear cause" severity failure;
  release_frames<='1';send(64);cycles(200);
  assert drops=0 and received=1 report "Post-reset recovery" severity failure;
  report "PASS registered cause conservation classification revert reset recovery";
  report "All tests completed.";wait;
 end process;
end;
