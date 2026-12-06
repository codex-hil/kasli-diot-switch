-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
-- Passive raw-GMII telemetry; no stream/control outputs and no implicit CDC.
-- invalidate_p asynchronously discards pairing and partial frames, preserving
-- lifetime totals. Release waits for two source edges and an idle boundary.
-- Length/no-RX_ERROR qualification is NOT a CRC or test-source identity check.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity rx_spacing_monitor is
 generic(TARGET_RAW_BYTES:positive:=1526;INTERVAL_WIDTH:positive:=64);
 port(clk,reset_p,invalidate_p,rx_valid,rx_error:in std_logic;
      words:out std_logic_vector(767 downto 0));
end;
architecture rtl of rx_spacing_monitor is
 type counters is array(0 to 10) of unsigned(63 downto 0);
 signal total:counters:=(others=>(others=>'0'));
 signal hr,pr:std_logic_vector(1 downto 0):="11";
 signal was_valid,bad,armed,min_valid:std_logic:='0';
 signal wait_idle:std_logic:='1';
 signal length:natural range 0 to TARGET_RAW_BYTES+1:=0;
 signal age:unsigned(INTERVAL_WIDTH-1 downto 0):=(others=>'0');
 signal eof,matching,expired,interval_valid:std_logic;
 signal interval_cycles:unsigned(63 downto 0);
 signal prior_hold:std_logic:='0';
 signal guard_sync:std_logic_vector(1 downto 0):="00";
 type event_pipe_t is array(0 to 2) of std_logic_vector(69 downto 0);
 signal events:event_pipe_t:=(others=>(others=>'0'));
 signal next_event:std_logic_vector(69 downto 0);
 signal commit_event:std_logic_vector(5 downto 0);
 signal commit_interval:unsigned(63 downto 0);
 constant MAX_AGE:unsigned(INTERVAL_WIDTH-1 downto 0):=(others=>'1');
 attribute ASYNC_REG:string;
 attribute ASYNC_REG of hr,pr,guard_sync:signal is "TRUE";
begin
 assert INTERVAL_WIDTH<=64 report "RX interval width exceeds exported64bits" severity failure;
 process(clk,reset_p) begin
  if reset_p='1' then hr<="11";elsif rising_edge(clk) then hr<=hr(0)&'0';end if;
 end process;
 process(clk,reset_p,invalidate_p) begin
  if reset_p='1' or invalidate_p='1' then pr<="11";
  elsif rising_edge(clk) then pr<=pr(0)&'0';end if;
 end process;
 eof<=was_valid and not rx_valid and not pr(1) and not wait_idle;
 matching<='1' when eof='1' and length=TARGET_RAW_BYTES and bad='0' and rx_error='0' else '0';
 expired<='1' when pr(1)='0' and armed='1' and age=MAX_AGE else '0';
 interval_valid<=matching and armed and not expired;
 interval_cycles<=resize(age,64)+1;
 -- The guard is the only direct control synchronizer for the
 -- asynchronously asserted pairing hold. Three event stages allow the two
 -- guard stages to veto/flush an event sampled at that invalidation boundary.
 -- Retained counter CEs must never use pr/tracking-register outputs directly.
 next_event(0)<=eof;next_event(1)<=matching;next_event(2)<=interval_valid;
 next_event(3)<=eof and (bad or rx_error);next_event(4)<=eof and not matching;
 next_event(5)<=expired;next_event(69 downto 6)<=std_logic_vector(interval_cycles);
 commit_event<=events(2)(5 downto 0);commit_interval<=unsigned(events(2)(69 downto 6));
 process(clk,hr) begin
  if hr(1)='1' then guard_sync<="00";events<=(others=>(others=>'0'));
  elsif rising_edge(clk) then
   guard_sync<=guard_sync(0)&pr(1);
   if guard_sync(1)='1' then events<=(others=>(others=>'0'));
   else events(0)<=next_event;events(1)<=events(0);events(2)<=events(1);end if;
  end if;
 end process;
 -- EOF intervals count local source cycles; no absolute cross-port timebase.
 process(clk,pr)
 begin
  if pr(1)='1' then
   was_valid<='0';bad<='0';armed<='0';wait_idle<='1';length<=0;age<=(others=>'0');
  elsif rising_edge(clk) then
   if guard_sync(1)='1' then
    was_valid<='0';bad<='0';armed<='0';wait_idle<='1';length<=0;age<=(others=>'0');
   else
   if armed='1' then
    if expired='1' then armed<='0';age<=(others=>'0');else age<=age+1;end if;
   end if;
   if wait_idle='1' then
    if rx_valid='0' then wait_idle<='0';end if;
   else
    was_valid<=rx_valid;
    if rx_valid='1' then
     if was_valid='0' then length<=1;bad<=rx_error;
     else
      if length<TARGET_RAW_BYTES+1 then length<=length+1;end if;
      bad<=bad or rx_error;
     end if;
    elsif eof='1' then
     if matching='1' then armed<='1';else armed<='0';end if;
     age<=(others=>'0');length<=0;bad<='0';
    end if;
   end if;
   end if;
  end if;
 end process;
 -- Slots0..8: all EOFs, matching frames, pairs, cumulative thresholds
 -- <2000/<3125/<5000/<6250, raw-error frames, pairing invalidations.
 -- Slot9: lifetime minimum (all ones until a valid pair; flag distinguishes).
 -- Slot10: interval timer expiries. Slot11: flags armed/min-valid/hold/wait-idle.
 -- All totals wrap modulo2^64. Invalidations coalesce simultaneous causes and
 -- repeated asynchronous assertions while held; this is not a raw pulse count.
 process(clk,hr)
 begin
  if hr(1)='1' then
   total<=(others=>(others=>'0'));total(9)<=(others=>'1');min_valid<='0';prior_hold<='0';
  elsif rising_edge(clk) then
   prior_hold<=guard_sync(1);
   if guard_sync(1)='1' then
    if prior_hold='0' then total(8)<=total(8)+1;end if;
   else
    if commit_event(0)='1' then
     total(0)<=total(0)+1;
     if commit_event(1)='1' then total(1)<=total(1)+1;end if;
     if commit_event(3)='1' then total(7)<=total(7)+1;end if;
    end if;
    if commit_event(4)='1' or commit_event(5)='1' then total(8)<=total(8)+1;end if;
    if commit_event(5)='1' then total(10)<=total(10)+1;end if;
    if commit_event(2)='1' then
     total(2)<=total(2)+1;min_valid<='1';
     if commit_interval<total(9) then total(9)<=commit_interval;end if;
     if commit_interval<2000 then total(3)<=total(3)+1;end if;
     if commit_interval<3125 then total(4)<=total(4)+1;end if;
     if commit_interval<5000 then total(5)<=total(5)+1;end if;
     if commit_interval<6250 then total(6)<=total(6)+1;end if;
    end if;
   end if;
  end if;
 end process;
 outputs:for n in 0 to 10 generate words(64*n+63 downto 64*n)<=std_logic_vector(total(n));end generate;
 words(767 downto 708)<=(others=>'0');
 words(707 downto 704)<=wait_idle & (pr(1) or guard_sync(1)) & min_valid & armed;
end;
