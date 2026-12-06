library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.tcam_constants.all;
entity fdb_wrap_capacity_tb is generic(USE_WRAP:boolean:=true);end;
architecture tb of fdb_wrap_capacity_tb is
 function policy return repl_policy is
 begin if USE_WRAP then return TCAM_REPL_WRAP;else return TCAM_REPL_PLRU;end if;end;
 function mac(k:integer) return std_logic_vector is
 begin return x"02000000" & std_logic_vector(to_unsigned(k,16));end;
 signal clk:std_logic:='0';signal rst:std_logic:='1';signal done:boolean:=false;
 signal query,key,result_key:std_logic_vector(47 downto 0):=(others=>'0');
 signal payload,result:std_logic_vector(1 downto 0):=(others=>'0');
 signal request,found,valid,error,write_valid,ready:std_logic:='0';
 signal suggested:integer range 0 to 63;
begin
 clk<=not clk after 4 ns when not done else '0';
 u:entity work.tcam_table generic map(IN_WIDTH=>48,OUT_WIDTH=>2,TABLE_SIZE=>64,
 REPL_MODE=>policy,TCAM_MODE=>TCAM_MODE_CONFIRM)
 port map(in_search=>query,in_next=>request,pre_search=>open,pre_meta=>open,pre_next=>open,
 out_search=>result_key,out_result=>result,out_meta=>open,out_found=>found,out_next=>valid,out_error=>error,
 cfg_suggest=>suggested,cfg_index=>suggested,cfg_search=>key,cfg_result=>payload,cfg_valid=>write_valid,cfg_ready=>ready,
 scan_ready=>open,scan_found=>open,scan_search=>open,scan_result=>open,scan_mask=>open,clk=>clk,reset_p=>rst);
 process(clk) begin if rising_edge(clk) and rst='0' then
  assert error='0' report "TCAM internal error" severity failure;
 end if;end process;
 process
  procedure put(k,value,expected_slot:integer) is
  begin
   key<=mac(k);payload<=std_logic_vector(to_unsigned(value,2));write_valid<='1';
   loop wait until rising_edge(clk);exit when ready='1';end loop;
   assert suggested=expected_slot report "Insertion slot not advanced key="&integer'image(k)&" slot="&integer'image(suggested)&" expected="&integer'image(expected_slot) severity failure;
   wait until falling_edge(clk);
  end;
  procedure finish_writes is begin
   write_valid<='0';for k in 1 to 10 loop wait until falling_edge(clk);end loop;
  end;
  procedure lookup(k:integer;expect_found:boolean;value:integer) is
  begin
   wait until falling_edge(clk);query<=mac(k);request<='1';
   wait until falling_edge(clk);request<='0';
   loop wait until rising_edge(clk);exit when valid='1';end loop;
   assert result_key=mac(k) report "Lookup key alignment mismatch" severity failure;
   if expect_found then
    assert found='1' report "Missing retained key="&integer'image(k) severity failure;
    assert result=std_logic_vector(to_unsigned(value,2)) report "Payload mismatch key="&integer'image(k) severity failure;
   else assert found='0' report "Evicted key remains present" severity failure;end if;
  end;
 begin
  wait for 100 ns;rst<='0';wait for 5 us;wait until falling_edge(clk);
  -- Keep cfg_valid asserted across all64 writes, matching the queued-learning trigger.
  for k in 1 to 64 loop put(k,k mod 4,k-1);end loop;
  finish_writes;
  assert suggested=0 report "Full-table pointer did not wrap" severity failure;
  for k in 1 to 64 loop lookup(k,true,k mod 4);end loop;
  report "PASS all64 entries retained";
  -- Duplicate updates payload at the existing slot; it must not consume an insertion slot.
  wait until falling_edge(clk);put(17,3,0);finish_writes;
  assert suggested=0 report "Duplicate advanced insertion pointer" severity failure;
  lookup(17,true,3);lookup(1,true,1);
  report "PASS duplicate payload update without allocation";
  wait until falling_edge(clk);put(65,1,0);put(66,2,1);finish_writes;
  assert suggested=2 report "Eviction pointer mismatch" severity failure;
  lookup(1,false,0);lookup(2,false,0);
  for k in 3 to 64 loop
   if k=17 then lookup(k,true,3);else lookup(k,true,k mod 4);end if;
  end loop;
  lookup(65,true,1);lookup(66,true,2);
  report "PASS oldest insertion eviction and remaining62 entries retained";
  report "All FDB capacity tests completed.";done<=true;wait;
 end process;
 process begin wait for 200 us;assert done report "FDB test watchdog" severity failure;wait;end process;
end;
