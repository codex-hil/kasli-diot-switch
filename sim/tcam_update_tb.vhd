library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
use work.tcam_constants.all;
entity tcam_update_tb is end;
architecture tb of tcam_update_tb is
 signal clk:std_logic:='0';signal rst:std_logic:='1';signal key,writekey:std_logic_vector(7 downto 0):=x"00";
 signal value,outvalue:std_logic_vector(3 downto 0):=x"0";signal valid,ready,query,found,done:std_logic:='0';
 signal idx:integer range 0 to 7;
begin
 clk<=not clk after 4 ns;
 u:entity work.tcam_table generic map(IN_WIDTH=>8,OUT_WIDTH=>4,TABLE_SIZE=>8,REPL_MODE=>TCAM_REPL_WRAP,TCAM_MODE=>TCAM_MODE_CONFIRM)
 port map(in_search=>key,in_next=>query,out_search=>open,pre_search=>open,pre_next=>open,out_result=>outvalue,out_found=>found,out_next=>done,out_error=>open,
 cfg_suggest=>idx,cfg_index=>idx,cfg_search=>writekey,cfg_result=>value,cfg_valid=>valid,cfg_ready=>ready,
 scan_ready=>open,scan_found=>open,scan_search=>open,scan_result=>open,scan_mask=>open,clk=>clk,reset_p=>rst);
 process
 procedure tick is begin wait until rising_edge(clk);wait for 1 ns;end;
 procedure put(k,v:integer) is variable accepted:boolean:=false;begin
 writekey<=std_logic_vector(to_unsigned(k,8));value<=std_logic_vector(to_unsigned(v,4));valid<='1';
 for n in 0 to 255 loop
  wait until falling_edge(clk);
  if ready='1' then tick;accepted:=true;exit;end if;
 end loop;
 assert accepted report "TCAM write did not complete" severity failure;valid<='0';tick;tick;
 end;
 procedure burst(k:integer) is variable accepted:boolean;begin
 writekey<=std_logic_vector(to_unsigned(k,8));valid<='1';
 for v in 4 to 7 loop
  value<=std_logic_vector(to_unsigned(v,4));accepted:=false;
  for n in 0 to 255 loop
   wait until falling_edge(clk);if ready='1' then tick;accepted:=true;exit;end if;
  end loop;
  assert accepted report "TCAM back-to-back write did not complete" severity failure;
 end loop;
 valid<='0';tick;tick;
 end;
 procedure check(k,v:integer) is variable received:boolean:=false;begin
 key<=std_logic_vector(to_unsigned(k,8));query<='1';tick;query<='0';
 for n in 0 to 31 loop
  wait until falling_edge(clk);
  if done='1' then
   assert found='1' and outvalue=std_logic_vector(to_unsigned(v,4)) report "TCAM duplicate update changed the wrong result index" severity failure;
   received:=true;exit;
  end if;
 end loop;
 assert received report "TCAM lookup did not complete" severity failure;tick;tick;
 end;
 begin
 for i in 0 to 7 loop tick;end loop;rst<='0';for i in 0 to 63 loop tick;end loop;
 put(16#11#,1);put(16#22#,2);check(16#11#,1);check(16#22#,2);
 put(16#11#,12);check(16#11#,12);check(16#22#,2);
 put(16#33#,3);check(16#33#,3);check(16#11#,12);
 burst(16#11#);check(16#11#,7);check(16#22#,2);check(16#33#,3);
 report "All tests completed.";wait;
 end process;
end;
