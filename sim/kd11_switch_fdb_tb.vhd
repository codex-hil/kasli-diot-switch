-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.kd11_switch_vectors.all;

entity kd11_switch_fdb_tb is end;
architecture tb of kd11_switch_fdb_tb is
 type counts_t is array(0 to 2) of natural;
 signal sfp_counts:counts_t:=(others=>0);
 signal clk:std_logic:='0';signal reset:std_logic:='1';
 signal lc,cv,cr,sr,sb,sv,sc,rv,re:std_logic_vector(7 downto 0):=(others=>'0');
 signal inject_data:std_logic_vector(23 downto 0):=(others=>'0');signal inject_valid:std_logic_vector(2 downto 0):="000";
 signal sfpcl:std_logic_vector(2 downto 0);signal sfpd:std_logic_vector(23 downto 0);signal sfpv:std_logic_vector(2 downto 0);
 signal cmd:std_logic_vector(2047 downto 0):=(others=>'0');signal gen:std_logic_vector(255 downto 0);
 signal snap:std_logic_vector(17919 downto 0);signal data:std_logic_vector(63 downto 0);
 function config(op,p:natural) return std_logic_vector is
 variable x:std_logic_vector(255 downto 0):=(others=>'0');
 begin
  x(7 downto 0):=std_logic_vector(to_unsigned(op,8));
  if op=1 or op=3 then
   x(39 downto 8):=std_logic_vector(to_unsigned(100,32));x(71 downto 40):=std_logic_vector(to_unsigned(3,32));
   x(103 downto 72):=x"00000400";x(151 downto 136):=x"003C";
   x(199 downto 152):=x"025650000008";x(200):='1';
  end if;return x;
 end;
begin
 clk<=not clk after 4 ns;sfpcl<=(others=>clk);
 lanes:for p in 0 to 7 generate lc(p)<=not lc(p) after (4+p)*1 ns;end generate;
 dut:entity work.kd11_switch_system port map(clk,reset,lc,sfpcl,sfpcl,"111","111",inject_data,inject_valid,"000",sfpd,sfpv,"111",cmd,cv,cr,sr,sb,sv,sc,gen,snap,'0','0','0',(others=>'0'),x"00000000","1111",open,open,open);
 monitors:for p in 0 to 2 generate
  process(clk)
   variable idx:natural range 0 to 72:=0;
  begin if rising_edge(clk) then
   if reset='1' then idx:=0;sfp_counts(p)<=0;
   elsif sfpv(p)='1' then
    assert ((p=0 and sfp_counts(p)<3) or (p/=0 and sfp_counts(p)<1)) and idx<72 report "extra SFP frame/byte" severity failure;
    if p=0 then
     assert sfpd(8*p+7 downto 8*p)=FDB_UNICAST(sfp_counts(p))(idx) report "learned unicast bytes" severity failure;
    else
     assert sfpd(8*p+7 downto 8*p)=INGRESS_FRAMES(0)(idx) report "warmup broadcast bytes" severity failure;
    end if;
    idx:=idx+1;
   elsif idx/=0 then
    assert idx=72 report "truncated SFP frame" severity failure;
    sfp_counts(p)<=sfp_counts(p)+1;idx:=0;
   end if;
  end if;end process;
 end generate;
 process
  procedure tick is begin wait until rising_edge(clk);wait for 1 ns;end;
  procedure send(op:natural) is begin
   loop tick;exit when cr=x"FF";end loop;
   wait until falling_edge(clk);
   for p in 0 to 7 loop cmd(256*p+255 downto 256*p)<=config(op,p);end loop;
   if op=1 then cv<=x"01";else cv<=x"FE";end if;tick;cv<=x"00";
   -- Readiness returns only after destination valid/ready acceptance.
   loop tick;exit when cr=x"FF";end loop;
  end;
  procedure capture is begin
   loop tick;exit when sb=x"00";end loop;
   sr<=x"FF";tick;sr<=x"00";
   loop tick;exit when sb=x"00" and sv=x"FF";end loop;
  end;
 begin
  tick;tick;reset<='0';for i in 0 to 8 loop tick;end loop;
  wait for 100 us;capture;
  for p in 0 to 7 loop assert unsigned(snap(2240*p+2179 downto 2240*p+2176))=0 report "boot not OFF" severity failure;end loop;
  -- Learn source8 from the physical raw ingress before sending to its MAC.
  for idx in 0 to 71 loop
   wait until falling_edge(clk);inject_data(7 downto 0)<=INGRESS_FRAMES(0)(idx);inject_valid(0)<='1';
  end loop;
  wait until falling_edge(clk);inject_valid(0)<='0';wait for 10 us;
  send(3);send(1);wait for 30 us;send(4);wait for 1 us;capture;
  assert unsigned(snap(63 downto 0))=3 report "source sent" severity failure;
  for p in 1 to 7 loop
   assert unsigned(snap(2240*p+191 downto 2240*p+128))=0 report "learned unicast leaked to virtual port" severity failure;
   assert snap(2240*p+2179 downto 2240*p+2176)="0000" report "unexpected analyzer state" severity failure;
  end loop;
  assert sfp_counts(0)=3 report "missing learned unicast" severity failure;
  for p in 1 to 2 loop assert sfp_counts(p)=1 report "learned unicast flooded to wrong physical port" severity failure;end loop;
  report "PASS learned FDB unicast: source8 warmup, three exact frames only on SFP0, no virtual or other-SFP leakage" severity note;
  reset<='1';wait for 2 ns;assert sv=x"00" report "stale snapshot after reset" severity failure;
  tick;reset<='0';for i in 0 to 8 loop tick;end loop;capture;
  for p in 0 to 7 loop assert unsigned(snap(2240*p+2179 downto 2240*p))=0 report "reset retained traffic or counters" severity failure;end loop;
  report "All tests completed." severity note;
  wait;
 end process;
 process begin wait for 500 us;assert false report "managed timeout" severity failure;end process;
end architecture;
