-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity tx_progress_monitor_tb is end;
architecture test of tx_progress_monitor_tb is
 signal clk,rst,pr,link,v,r:std_logic:='0';
 signal words:std_logic_vector(511 downto 0);
 signal done:boolean:=false;
begin
 clk<=not clk after 4 ns when not done else '0';
 dut:entity work.tx_progress_monitor port map(clk,rst,pr,link,v,r,words);
 process
 type expected_t is array(0 to 7) of natural;
 variable expected:expected_t:=(others=>0);
 variable run,maxrun:natural:=0;
 variable lastblock,lastlink,lastreset:boolean:=false;
 procedure cycle(reset,portreset,up,valid,ready:boolean) is
 variable blocked,active:boolean;
 begin
  wait until falling_edge(clk);
  if reset then rst<='1';else rst<='0';end if;
  if portreset then pr<='1';else pr<='0';end if;
  if up then link<='1';else link<='0';end if;
  if valid then v<='1';else v<='0';end if;
  if ready then r<='1';else r<='0';end if;
  wait until rising_edge(clk);wait for 1 ns;
  if reset then
   expected:=(others=>0);run:=0;maxrun:=0;lastblock:=false;lastlink:=false;lastreset:=false;
  else
   active:=not portreset and up;blocked:=active and valid and not ready;
   expected(0):=expected(0)+1;
   if active and valid and ready then expected(1):=expected(1)+1;end if;
   if blocked then
    expected(2):=expected(2)+1;run:=run+1;
    if not lastblock then expected(3):=expected(3)+1;end if;
    if run>maxrun then maxrun:=run;end if;
   else run:=0;end if;
   expected(4):=maxrun;
   if lastlink and not up then expected(5):=expected(5)+1;end if;
   if not lastreset and portreset then expected(6):=expected(6)+1;end if;
   if not active then expected(7):=expected(7)+1;end if;
   lastblock:=blocked;lastlink:=up;lastreset:=portreset;
  end if;
  for n in 0 to 7 loop
   assert unsigned(words(64*n+63 downto 64*n))=expected(n)
    report "TX monitor mismatch word" & integer'image(n) severity failure;
  end loop;
 end;
 begin
 cycle(true,true,false,false,false);
 -- Idle low READY is not backpressure; link/reset inactivity is separate.
 for n in 1 to 7 loop cycle(false,false,true,false,false);end loop;
 for n in 1 to 11 loop cycle(false,false,true,true,false);end loop;
 cycle(false,false,true,true,true);
 for n in 1 to 3 loop cycle(false,false,true,true,false);end loop;
 cycle(false,true,true,true,false);cycle(false,true,true,true,false);
 cycle(false,false,false,true,false);cycle(false,false,false,true,false);
 for n in 1 to 17 loop cycle(false,false,true,true,false);end loop;
 cycle(false,false,true,false,true);
 -- Exhaust all status/handshake combinations, repeated reset/link edges.
 for repeat in 1 to 3 loop
  for bits in 0 to 15 loop
   cycle(false,(bits/8) mod 2=1,(bits/4) mod 2=1,(bits/2) mod 2=1,bits mod 2=1);
  end loop;
 end loop;
 assert expected(4)=17 and expected(5)>0 and expected(6)>0 severity failure;
 cycle(true,false,true,true,false);
 cycle(false,false,true,true,false);cycle(false,false,true,true,true);
 report "PASS passive TX monitor: per-cycle eight-word scoreboard, idle filtering, longest run, reset/link edges and lifetime reset";
 report "All tests completed.";done<=true;wait;
 end process;
end;
