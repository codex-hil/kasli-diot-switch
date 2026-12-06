-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.env.all;
entity virtual_command_mailbox_tb is end;
architecture tb of virtual_command_mailbox_tb is
 signal sc,dc:std_logic:='0';signal running:boolean:=true;
 signal reset:std_logic:='1';signal sv,sr,dv,dr:std_logic:='0';
 signal sd,dd:std_logic_vector(255 downto 0):=(others=>'0');
 function pattern(n:natural) return std_logic_vector is
 variable x:std_logic_vector(255 downto 0);
 begin for i in 0 to 7 loop x(32*i+31 downto 32*i):=std_logic_vector(to_unsigned(n*100+i,32));end loop;return x;end;
begin
 sc<=not sc after 4 ns;
 process begin wait for 7 ns;if running then dc<=not dc;else dc<='0';end if;end process;
 dut:entity work.virtual_command_mailbox port map(sc,dc,reset,sd,sv,sr,dd,dv,dr);
 process
  procedure st is begin wait until rising_edge(sc);wait for 1 ns;end;
  procedure dt is begin wait until rising_edge(dc);wait for 1 ns;end;
  procedure submit(n:natural) is begin
   loop st;exit when sr='1';end loop;
   wait until falling_edge(sc);sd<=pattern(n);sv<='1';st;sv<='0';sd<=(others=>'1');
  end;
 begin
  st;st;reset<='0';
  for n in 1 to 20 loop
   submit(n);
   loop dt;exit when dv='1';end loop;
   for i in 0 to n mod 5 loop
    assert dd=pattern(n) and dv='1' and sr='0' report "incoherent/stalled command" severity failure;dt;
   end loop;
   dr<='1';dt;dr<='0';
   for i in 0 to 4 loop dt;assert dv='0' report "duplicate command" severity failure;end loop;
  end loop;
  -- Cancel a command whose destination clock is stopped.
  running<=false;wait for 30 ns;submit(99);st;
  assert sr='0' severity failure;
  reset<='1';wait for 3 ns;
  assert dv='0' and sr='0' report "reset failed with stopped clock" severity failure;
  st;reset<='0';st;st;st;running<=true;
  for i in 0 to 8 loop dt;assert dv='0' report "stale command after reset" severity failure;end loop;
  submit(101);loop dt;exit when dv='1';end loop;
  assert dd=pattern(101) report "fresh command after reset" severity failure;
  dr<='1';dt;dr<='0';
  report "PASS coherent command mailbox: 20 transfers, backpressure, no duplicates, stopped-clock reset and recovery" severity note;
  std.env.stop;wait;
 end process;
 process begin wait for 100 us;assert false report "mailbox timeout" severity failure;end process;
end architecture;
