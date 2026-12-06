-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity diagnostic_event_bank_tb is end;
architecture test of diagnostic_event_bank_tb is
 signal sc,dc,rst,request,busy,valid,completed:std_logic:='0';
 signal running:boolean:=true;
 signal done:boolean:=false;
 signal events:std_logic_vector(2 downto 0):="000";
 signal enabled:std_logic:='0';
 signal total:natural:=0;
 signal data:std_logic_vector(191 downto 0);
 signal gen:std_logic_vector(31 downto 0);
begin
 dc<=not dc after 5 ns when not done else '0';
 process begin
  wait for 7 ns;if running then sc<=not sc;else sc<='0';end if;
  if done then wait;end if;
 end process;
 -- Two simultaneous full-rate channels and one inactive channel.
 events<=enabled & '0' & enabled;
 process(sc,rst) begin
  if rst='1' then total<=0;
  elsif rising_edge(sc) and enabled='1' then total<=total+1;end if;
 end process;
 u:entity work.diagnostic_event_bank generic map(3,64)
  port map(sc,dc,rst,events,request,busy,valid,completed,gen,data);
 process
 procedure tick is begin wait until rising_edge(dc);wait for 1 ns;end;
 procedure issue is begin
  assert busy='0' severity failure;request<='1';tick;request<='0';
  assert valid='0' and busy='1' severity failure;
 end;
 procedure finish is
 variable found:boolean:=false;
 begin
  for n in 1 to 30 loop tick;if completed='1' then found:=true;exit;end if;end loop;
  assert found and valid='1' and busy='0' report "completion timeout" severity failure;
  assert data(63 downto 0)=data(191 downto 128) and unsigned(data(127 downto 64))=0
   report "simultaneous event conservation" severity failure;
 end;
 variable previous,expected:natural:=0;
 variable saved:std_logic_vector(191 downto 0);
 begin
 rst<='1';wait for 3 ns;rst<='0';wait for 100 ns;enabled<='1';
 wait for 5 us;
 for n in 1 to 20 loop
  issue;finish;
  assert unsigned(gen)=n and unsigned(data(63 downto 0))>previous
   and unsigned(data(63 downto 0))<=total report "stale or future totals" severity failure;
  previous:=to_integer(unsigned(data(63 downto 0)));saved:=data;
  for k in 1 to 5 loop tick;assert data=saved report "published bank changed" severity failure;end loop;
 end loop;
 -- Quiesce events, so the final read must match an independent exact count.
 enabled<='0';wait for 30 ns;expected:=total;issue;finish;
 assert unsigned(data(63 downto 0))=expected and expected>255
  report "final count mismatch" severity failure;
 report "Exact conserved events per active channel: " & integer'image(expected) severity note;
 saved:=data;running<=false;wait for 30 ns;issue;
 for n in 1 to 40 loop tick;
  assert busy='1' and valid='0' and completed='0' and data=saved severity failure;
 end loop;
 running<=true;finish;
 assert unsigned(data(63 downto 0))=expected report "clock stop cleared counters" severity failure;
 -- Shared global reset is the sole lifetime clear in this interface.
 rst<='1';wait for 2 ns;rst<='0';wait for 100 ns;issue;finish;
 assert unsigned(data)=0 and unsigned(gen)=1 report "reset did not clear totals" severity failure;
 report "All tests completed." severity note;done<=true;wait;
 end process;
end;
