-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
entity rx_spacing_snapshot_tb is end;
architecture tb of rx_spacing_snapshot_tb is
 signal clk,dc,rst,v:std_logic:='0';signal done,source_done:boolean:=false;
 signal words,captured:std_logic_vector(767 downto 0);
 signal req,busy,valid,completed:std_logic:='0';signal generation:std_logic_vector(31 downto 0);
 function n(w:std_logic_vector;index:natural) return natural is begin return to_integer(unsigned(w(64*index+31 downto 64*index)));end;
begin
 clk<=not clk after 4 ns when not done else '0';
 dc<=not dc after 6500 ps when not done else '0';
 u:entity work.rx_spacing_monitor generic map(TARGET_RAW_BYTES=>2) port map(clk,rst,'0',v,'0',words);
 snap:entity work.diagnostic_snapshot generic map(WIDTH=>768) port map(clk,dc,rst,words,req,busy,valid,completed,generation,captured);
 process
  procedure tick(value:std_logic) is begin wait until falling_edge(clk);v<=value;wait until rising_edge(clk);wait for 1 ns;end;
 begin
  rst<='1';for i in 1 to 5 loop tick('0');end loop;rst<='0';for i in 1 to 6 loop tick('0');end loop;
  for frame in 1 to 200 loop tick('1');tick('1');tick('0');end loop;
  source_done<=true;wait;
 end process;
 process
  procedure dtick is begin wait until rising_edge(dc);wait for 1 ns;end;
  variable finished:boolean;variable frames,pairs,count,epoch:natural:=0;
 begin
  wait until rst='1';wait until rst='0';for i in 1 to 6 loop dtick;end loop;
  loop
   assert busy='0' severity failure;
   wait until falling_edge(dc);req<='1';wait until falling_edge(dc);req<='0';finished:=false;
   for i in 1 to 40 loop dtick;if completed='1' then finished:=true;exit;end if;end loop;
   assert finished and valid='1' report "Coherent snapshot did not finish" severity failure;
   count:=count+1;epoch:=epoch+1;assert unsigned(generation)=epoch report "Snapshot generation" severity failure;
   frames:=n(captured,0);pairs:=n(captured,2);
   assert n(captured,1)=frames and frames<=200 report "Torn all/matching frame counts" severity failure;
   if frames=0 then assert pairs=0 severity failure;else assert pairs=frames-1 report "Torn frame/pair counts" severity failure;end if;
   for k in 3 to 6 loop assert n(captured,k)=pairs report "Torn cumulative thresholds" severity failure;end loop;
   assert n(captured,7)=0 and n(captured,8)=0 and n(captured,10)=0 severity failure;
   if pairs>0 then assert n(captured,9)=3 and captured(705)='1' report "Torn minimum/validity" severity failure;end if;
   exit when source_done and frames=200;
   dtick;
  end loop;
  assert count>=20 report "Insufficient snapshots during changing source" severity failure;
  report "SNAPSHOTS count="&integer'image(count)&" frames="&integer'image(frames)&" pairs="&integer'image(pairs);
  report "PASS coherent snapshots while source counters change. All tests completed.";
  done<=true;wait;
 end process;
 process begin wait for 30 us;assert done report "Snapshot stress watchdog" severity failure;wait;end process;
end;
