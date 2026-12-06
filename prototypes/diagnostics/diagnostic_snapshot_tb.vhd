-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity diagnostic_snapshot_tb is end;
architecture test of diagnostic_snapshot_tb is
 signal sc,dc,rst,request,busy,valid,completed:std_logic:='0';
 signal running:boolean:=true;
 signal done:boolean:=false;
 signal count:unsigned(31 downto 0):=(others=>'0');
 signal input,data:std_logic_vector(63 downto 0);
 signal generation:std_logic_vector(31 downto 0);
begin
 dc<=not dc after 5 ns when not done else '0';
 process begin
  wait for 7 ns;
  if running then sc<=not sc;else sc<='0';end if;
  if done then wait;end if;
 end process;
 process(sc,rst) begin
  if rst='1' then count<=(others=>'0');
  elsif rising_edge(sc) then count<=count+1;end if;
 end process;
 input<=std_logic_vector(count)&std_logic_vector(not count);
 u:entity work.diagnostic_snapshot port map(sc,dc,rst,input,request,busy,valid,completed,generation,data);
 process
 procedure tick is begin wait until rising_edge(dc);wait for 1 ns;end;
 procedure issue is begin assert busy='0' severity failure;request<='1';tick;request<='0';end;
 procedure finish is
 variable found:boolean:=false;
 begin
  for n in 1 to 30 loop tick;if completed='1' then found:=true;exit;end if;end loop;
  assert found and valid='1' and busy='0' report "completion timeout" severity failure;
  assert data(31 downto 0)=not data(63 downto 32) report "torn snapshot" severity failure;
 end;
 variable saved:std_logic_vector(63 downto 0);
 begin
 rst<='1';wait for 3 ns;rst<='0';for n in 1 to 5 loop tick;end loop;
 assert valid='0' and unsigned(generation)=0 severity failure;
 for k in 1 to 20 loop
  issue;assert valid='0' and busy='1' severity failure;finish;
  assert unsigned(generation)=k severity failure;
  saved:=data;for n in 1 to 5 loop tick;assert data=saved and completed='0' severity failure;end loop;
 end loop;
 -- No source edge means no fresh completion. Repeated busy requests are ignored.
 running<=false;wait for 30 ns;issue;request<='1';
 for n in 1 to 40 loop tick;
  assert busy='1' and valid='0' and completed='0' and data=saved
   report "stopped source falsely completed" severity failure;
 end loop;
 request<='0';running<=true;finish;
 assert unsigned(generation)=21 severity failure;
 for n in 1 to 10 loop tick;assert completed='0' severity failure;end loop;
 -- Reset a pending request while the source clock is stopped.
 running<=false;wait for 30 ns;issue;rst<='1';wait for 1 ns;
 assert valid='0' and unsigned(generation)=0 and unsigned(data)=0 severity failure;
 rst<='0';for n in 1 to 6 loop tick;end loop;
 running<=true;for n in 1 to 15 loop tick;assert completed='0' severity failure;end loop;
 issue;finish;assert unsigned(generation)=1 severity failure;
 report "All tests completed." severity note;done<=true;wait;
 end process;
end;
