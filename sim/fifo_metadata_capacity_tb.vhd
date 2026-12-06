library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
entity fifo_metadata_capacity_tb is end;
architecture tb of fifo_metadata_capacity_tb is
 signal clk:std_logic:='0';signal rst:std_logic:='1';
 signal wr,last,release_frames,ov,valid,olast:std_logic:='0';
 signal data:std_logic_vector(7 downto 0):=(others=>'0');
 signal od:std_logic_vector(63 downto 0);signal nlast:integer range 0 to 8;
 signal drops,received:integer:=0;signal paused:std_logic;
begin
 clk<=not clk after 4 ns;paused<=not release_frames;
 u:entity work.fifo_packet generic map(INPUT_BYTES=>1,OUTPUT_BYTES=>8,BUFFER_KBYTES=>2,MAX_PACKETS=>16,MAX_PKT_BYTES=>1536)
 port map(in_clk=>clk,in_data=>data,in_last_commit=>last,in_last_revert=>'0',in_write=>wr,
 in_reset=>open,in_overflow=>ov,in_hfull=>open,in_qfull=>open,in_pct_full=>open,
 out_clk=>clk,out_data=>od,out_nlast=>nlast,out_pkt_meta=>open,out_last=>olast,out_valid=>valid,
 out_ready=>'1',out_reset=>open,out_overflow=>open,out_hfull=>open,out_qfull=>open,
 out_pause=>paused,reset_p=>rst);
 process(clk)
  variable offset:integer:=0;
 begin if rising_edge(clk) then
  if rst='1' then drops<=0;received<=0;offset:=0;
  else
   if ov='1' then drops<=drops+1;end if;
   if valid='1' then
    for k in 0 to 7 loop
     assert od(63-8*k downto 56-8*k)=std_logic_vector(to_unsigned((received*17+offset+k) mod 256,8)) report "Metadata recovery payload" severity failure;
    end loop;
    offset:=offset+8;
    if olast='1' then
     assert nlast=8 and offset=64 report "Metadata recovery length" severity failure;
     received<=received+1;offset:=0;
    end if;
   end if;
  end if;
 end if;end process;
 process
  procedure cycles(n:positive) is begin for k in 1 to n loop wait until falling_edge(clk);end loop;end;
 begin
  cycles(20);rst<='0';cycles(50);
  for f in 0 to 19 loop
   for b in 0 to 63 loop
    wait until falling_edge(clk);wr<='1';data<=std_logic_vector(to_unsigned((17*f+b) mod 256,8));
    if b=63 then last<='1';else last<='0';end if;
   end loop;
   wait until falling_edge(clk);wr<='0';last<='0';cycles(20);
  end loop;
  cycles(50);assert drops>0 and drops<20 and received=0 report "Expected metadata-capacity rejection" severity failure;
  release_frames<='1';cycles(1000);
  assert received+drops=20 report "Metadata recovery conservation" severity failure;
  report "PASS metadata capacity rejection, exact accepted payload and recovery";
  report "All tests completed.";wait;
 end process;
end;
