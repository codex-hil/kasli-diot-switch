-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
entity rx_spacing_monitor_tb is end;
architecture tb of rx_spacing_monitor_tb is
 signal clk,dc:std_logic:='0';signal run_clock:boolean:=true;signal done:boolean:=false;
 signal rst,inv,v,e,mv,me:std_logic:='0';signal words,mini:std_logic_vector(767 downto 0);
 signal request,busy,valid,completed:std_logic:='0';signal generation:std_logic_vector(31 downto 0);signal captured:std_logic_vector(767 downto 0);
 type periods is array(natural range<>) of positive;
 constant boundaries:periods:=(1538,1999,2000,3124,3125,4999,5000,6249,6250);
 function n(w:std_logic_vector;index:natural) return natural is begin return to_integer(unsigned(w(64*index+31 downto 64*index)));end;
begin
 clk<=not clk after 4 ns when run_clock and not done else '0';dc<=not dc after 5 ns when not done else '0';
 u:entity work.rx_spacing_monitor port map(clk,rst,inv,v,e,words);
 small:entity work.rx_spacing_monitor generic map(TARGET_RAW_BYTES=>2,INTERVAL_WIDTH=>4) port map(clk,rst,inv,mv,me,mini);
 snap:entity work.diagnostic_snapshot generic map(WIDTH=>768) port map(clk,dc,rst,words,request,busy,valid,completed,generation,captured);
 process
  procedure tick(value:std_logic:='0';error:std_logic:='0') is begin
   wait until falling_edge(clk);v<=value;e<=error;wait until rising_edge(clk);wait for 1 ns;
  end;
  procedure mtick(value:std_logic:='0') is begin wait until falling_edge(clk);mv<=value;wait until rising_edge(clk);wait for 1 ns;end;
  procedure mframe is begin mtick('1');mtick('1');mtick('0');end;
  procedure idle(count:natural) is begin for i in 1 to count loop tick;end loop;end;
  procedure reset_all is begin rst<='1';idle(4);rst<='0';idle(5);end;
  procedure frame(length:positive:=1526;error_byte:integer:=-1;terminal_error:std_logic:='0') is begin
   for b in 0 to length-1 loop
    if b=error_byte then tick('1','1');else tick('1','0');end if;
   end loop;
   tick('0',terminal_error);
  end;
  procedure pair(period:positive) is begin frame;idle(period-1526-1);frame;end;
  procedure capture is variable finished:boolean:=false;
  begin
   wait until falling_edge(dc);request<='1';wait until falling_edge(dc);request<='0';
   for i in 1 to 40 loop wait until rising_edge(dc);wait for 1 ns;if completed='1' then finished:=true;exit;end if;end loop;
   assert finished and valid='1' and captured=words report "Snapshot coherence" severity failure;
  end;
  variable saved:std_logic_vector(767 downto 0);variable old_invalid:natural;
 begin
  for k in boundaries'range loop
   reset_all;pair(boundaries(k));idle(4);
   assert n(words,0)=2 and n(words,1)=2 and n(words,2)=1 and n(words,9)=boundaries(k) report "EOF interval off-by-one" severity failure;
   assert n(words,3)=boolean'pos(boundaries(k)<2000) and n(words,4)=boolean'pos(boundaries(k)<3125) and n(words,5)=boolean'pos(boundaries(k)<5000) and n(words,6)=boolean'pos(boundaries(k)<6250) report "Threshold boundary" severity failure;
   assert n(words,7)=0 and n(words,8)=0 and n(words,10)=0 and words(705 downto 704)="11" severity failure;
   capture;
  end loop;
  report "PASS nine exact interval/threshold boundaries and coherent snapshots";
  reset_all;frame;frame(60);frame;idle(4);assert n(words,0)=3 and n(words,1)=2 and n(words,2)=0 and n(words,8)=1 severity failure;
  frame(1527);frame;idle(4);assert n(words,1)=3 and n(words,2)=0 and n(words,8)=2 severity failure;
  frame(4096);frame;idle(4);assert n(words,1)=4 and n(words,2)=0 and n(words,8)=3 report "Length saturation" severity failure;
  for pos in 0 to 2 loop
   reset_all;frame;
   if pos=0 then frame(1526,0);elsif pos=1 then frame(1526,763);else frame(1526,-1,'1');end if;
   frame;idle(4);assert n(words,0)=3 and n(words,1)=2 and n(words,2)=0 and n(words,7)=1 and n(words,8)=1 report "RX error pair isolation" severity failure;
  end loop;
  reset_all;frame;idle(11);tick('0','1');idle(10);frame;idle(4);
  assert n(words,1)=2 and n(words,2)=1 and n(words,7)=0 report "Idle RX_ERROR poisoned next frame" severity failure;
  reset_all;frame;frame(1525);frame;idle(4);
  assert n(words,1)=2 and n(words,2)=0 and n(words,8)=1 report "Target minus one accepted" severity failure;
  reset_all;pair(6250);idle(11);frame;idle(5000-1526-1);frame;idle(4);
  assert n(words,1)=4 and n(words,2)=3 and n(words,9)=1538 and n(words,3)=1 and n(words,4)=1 and n(words,5)=1 and n(words,6)=2 report "Cumulative bins or lifetime minimum" severity failure;
  report "PASS lengths, oversize saturation, first/middle/termination errors and idle error isolation";
  reset_all;pair(1538);idle(4);saved:=words;old_invalid:=n(words,8);
  -- Invalidate between source edges, including an entire pulse while stopped.
  wait until falling_edge(clk);run_clock<=false;wait for 1 ns;inv<='1';wait for 2 ns;inv<='0';wait for 100 ns;
  assert words(704)='0' and words(706)='1' and n(words,1)=n(saved,1) and n(words,2)=n(saved,2) report "Stopped-clock asynchronous invalidation" severity failure;
  -- Generic mailbox has no internal timeout: a caller must bound this wait.
  wait until falling_edge(dc);request<='1';wait until falling_edge(dc);request<='0';
  for i in 1 to 20 loop wait until rising_edge(dc);wait for 1 ns;end loop;
  assert busy='1' and valid='0' and completed='0' report "Stopped source fabricated fresh snapshot" severity failure;
  run_clock<=true;idle(12);
  assert n(words,8)=old_invalid+1 report "Invalidation episode lost/doubled" severity failure;
  frame;idle(4);assert n(words,2)=1 and n(words,1)=3 report "Pair across clock-stop/reset" severity failure;
  -- Held invalidation counts once and discards a frame fragment until idle.
  inv<='1';idle(4);v<='1';inv<='0';
  for i in 1 to 1530 loop tick('1');end loop;
  tick;idle(2);frame;idle(4);
  assert n(words,0)=4 and n(words,1)=4 and n(words,2)=1 report "Partial tail accepted after invalidation" severity failure;
  assert n(words,8)=old_invalid+2 severity failure;
  report "PASS async invalidation, held/coalesced episode, stopped clock and fragment resynchronization";
  reset_all;
  -- Reduced-width timer expires instead of classifying a wrapped interval.
  mframe;idle(20);
  assert n(mini,0)=1 and n(mini,1)=1 and n(mini,2)=0 and n(mini,10)=1 and n(mini,8)=1 and mini(704)='0' report "Timer rollover not fail-closed" severity failure;
  mframe;idle(4);
  assert n(mini,2)=0 and n(mini,1)=2 report "Wrapped pair falsely admitted" severity failure;
  idle(3);mframe;idle(4);
  assert n(mini,2)=1 and n(mini,9)=10 report "Pair recovery after timer expiry" severity failure;
  reset_all;mframe;idle(12);mframe;idle(4);
  assert n(mini,1)=2 and n(mini,2)=1 and n(mini,9)=15 and n(mini,10)=0 report "Maximum representable interval rejected" severity failure;
  reset_all;mframe;idle(13);mframe;idle(4);
  assert n(mini,1)=2 and n(mini,2)=0 and n(mini,10)=1 and mini(704)='1' report "Expiry coincident with matching EOF" severity failure;
  mframe;idle(4);assert n(mini,2)=1 and n(mini,9)=7 report "Matching EOF failed to rearm after expiry" severity failure;
  for phase in 0 to 7 loop
   reset_all;frame;idle(4);frame;
   wait for phase*1 ns;inv<='1';wait for 2 ns;inv<='0';idle(16);
   assert n(words,0)=n(words,1) and n(words,0)>=1 and n(words,0)<=2 and n(words,2)=n(words,0)-1 and n(words,8)=1 and words(704)='0' report "Invalidation event quarantine" severity failure;
   saved:=words;frame;idle(4);
   assert n(words,1)=n(saved,1)+1 and n(words,2)=n(saved,2) report "Cross-invalidation pair leaked" severity failure;
  end loop;
  report "PASS eight invalidation phases: atomic/quarantined event counts and no cross-reset interval";
  -- Global history reset asynchronously clears totals with the source stopped.
  wait until falling_edge(clk);run_clock<=false;wait for 1 ns;rst<='1';wait for 2 ns;
  assert n(words,0)=0 and n(words,1)=0 and n(words,2)=0 and words(705)='0' and unsigned(words(639 downto 576))=(63 downto 0=>'1') severity failure;
  assert busy='1' and valid='0' severity failure;
  report "PASS reduced timer overflow/recovery and stopped-clock global reset. All tests completed.";
  done<=true;
  wait;
 end process;
 process begin wait for 2 ms;assert done report "Watchdog or testbench did not stop" severity failure;wait;end process;
end;
