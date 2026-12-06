-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.env.all;
entity virtual_port_bank_tb is end;
architecture tb of virtual_port_bank_tb is
 signal clocks,resets,start,stop,arm,disarm,valid,err,gb,aa,ab,ac,done:std_logic_vector(7 downto 0):=(others=>'0');
 signal counts,periods,runs,bad,observed:std_logic_vector(255 downto 0):=(others=>'0');
 signal sizes:std_logic_vector(127 downto 0):=(others=>'0');
 signal dst:std_logic_vector(383 downto 0):=(others=>'0');
 signal masks:std_logic_vector(87 downto 0):=(others=>'0');
 signal data:std_logic_vector(63 downto 0);
 signal sent,rejected:std_logic_vector(511 downto 0);
 signal stats:std_logic_vector(6655 downto 0);
 signal sg:std_logic_vector(5631 downto 0);signal sl:std_logic_vector(2815 downto 0);
begin
 dut:entity work.virtual_port_bank port map(clocks,resets,start,stop,arm,disarm,
  counts,periods,runs,bad,sizes,dst,runs,counts,sizes,masks,dst,
  data,valid,err,data,valid,x"FF",gb,aa,ab,ac,sent,rejected,stats,observed,sg,sl);
 lanes:for p in 0 to 7 generate
  constant frame_bytes:positive:=60+452*(p mod 2);
  constant n:positive:=p+2;
 begin
  clocks(p)<=not clocks(p) after (4+p)*1 ns;
  process
   procedure tick is begin wait until rising_edge(clocks(p));wait for 1 ns;end;
  begin
   resets(p)<='1';counts(32*p+31 downto 32*p)<=std_logic_vector(to_unsigned(n,32));
   periods(32*p+31 downto 32*p)<=std_logic_vector(to_unsigned(frame_bytes+24+p,32));
   runs(32*p+31 downto 32*p)<=std_logic_vector(to_unsigned(101+p,32));
   sizes(16*p+15 downto 16*p)<=std_logic_vector(to_unsigned(frame_bytes,16));
   dst(48*p+47 downto 48*p)<=x"025650000000" or std_logic_vector(to_unsigned(p+1,48));
   masks(11*p+p)<='1';
   tick;tick;resets(p)<='0';tick;tick;
   assert valid(p)='0' and gb(p)='0' and aa(p)='0' and ac(p)='0' report "reset must leave endpoint OFF" severity failure;
   arm(p)<='1';tick;arm(p)<='0';tick;
   start(p)<='1';tick;start(p)<='0';
   for i in 0 to 10000 loop
    tick;
    exit when gb(p)='0';
    assert i<10000 report "generator timeout" severity failure;
   end loop;
   tick;tick;disarm(p)<='1';tick;disarm(p)<='0';tick;
   assert ac(p)='1' and aa(p)='0' and ab(p)='0' report "lane did not complete" severity failure;
   assert unsigned(sent(64*p+63 downto 64*p))=n and unsigned(rejected(64*p+63 downto 64*p))=0 severity failure;
   assert unsigned(stats(832*p+63 downto 832*p))=n and unsigned(stats(832*p+127 downto 832*p+64))=n severity failure;
   for c in 2 to 12 loop
    assert unsigned(stats(832*p+64*c+63 downto 832*p+64*c))=0 report "unexpected analyzer counter" severity failure;
   end loop;
   assert observed(32*p+31 downto 32*p)=runs(32*p+31 downto 32*p) severity failure;
   assert unsigned(sg(704*p+64*p+63 downto 704*p+64*p))=n severity failure;
   assert unsigned(sl(352*p+32*p+31 downto 352*p+32*p))=n severity failure;
   assert err(p)='0' severity failure;
   done(p)<='1';wait;
  end process;
 end generate;
 process begin
  wait until done=x"FF";
  report "PASS eight local endpoint loopbacks, distinct clocks, source identity, finite counts and reset OFF" severity note;
  std.env.stop;wait;
 end process;
 process begin wait for 1 ms;assert false report "bank timeout" severity failure;end process;
end architecture;
