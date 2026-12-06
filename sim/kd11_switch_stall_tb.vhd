-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.kd11_switch_vectors.all;

entity kd11_switch_stall_tb is end;
architecture tb of kd11_switch_stall_tb is
 type counts_t is array(0 to 2) of natural;
 signal sfp_counts:counts_t:=(others=>0);
 signal clk:std_logic:='0';signal reset:std_logic:='1';
 signal lc,cv,cr,sr,sb,sv,sc,rv,re:std_logic_vector(7 downto 0):=(others=>'0');
 signal ready:std_logic_vector(2 downto 0):="111";signal cycle:natural:=0;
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
   x(199 downto 152):=x"FFFFFFFFFFFF";x(200):='1';
  end if;return x;
 end;
begin
 clk<=not clk after 4 ns;sfpcl<=(others=>clk);
 lanes:for p in 0 to 7 generate lc(p)<=not lc(p) after (4+p)*1 ns;end generate;
 dut:entity work.kd11_switch_system port map(clk,reset,lc,sfpcl,sfpcl,"111","111",x"000000","000","000",sfpd,sfpv,ready,cmd,cv,cr,sr,sb,sv,sc,gen,snap,'0','0','0',(others=>'0'),x"00000000","1111",open,open,open);
 process(clk) begin if rising_edge(clk) then cycle<=cycle+1;end if;end process;
 stalls:for p in 0 to 2 generate
  ready(p)<='0' when (cycle+p) mod 7<2 else '1';
 end generate;
 monitors:for p in 0 to 2 generate
  process(clk)
   variable idx:natural range 0 to 72:=0;
   variable stalled:boolean:=false;variable previous:std_logic_vector(7 downto 0);
   variable stall_count:natural:=0;
  begin if rising_edge(clk) then
   if reset='1' then idx:=0;sfp_counts(p)<=0;stalled:=false;stall_count:=0;
   else
    if stalled then assert sfpv(p)='1' and sfpd(8*p+7 downto 8*p)=previous report "unstable stalled SFP beat" severity failure;end if;
    stalled:=sfpv(p)='1' and ready(p)='0';previous:=sfpd(8*p+7 downto 8*p);
    if stalled then stall_count:=stall_count+1;end if;
    if sfpv(p)='1' and ready(p)='1' then
    assert sfp_counts(p)<3 and idx<72 report "extra SFP frame/byte" severity failure;
    assert sfpd(8*p+7 downto 8*p)=FRAMES(sfp_counts(p))(idx) report "SFP byte mismatch including preamble/FCS" severity failure;
    idx:=idx+1;
   elsif sfpv(p)='0' and idx/=0 then
    assert idx=72 report "truncated SFP frame" severity failure;
    sfp_counts(p)<=sfp_counts(p)+1;idx:=0;assert stall_count>0 report "no output stalls exercised" severity failure;
   end if;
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
  send(3);send(1);wait for 30 us;send(4);wait for 1 us;capture;
  assert unsigned(snap(63 downto 0))=3 report "source sent" severity failure;
  for p in 1 to 7 loop
   assert unsigned(snap(2240*p+255 downto 2240*p+192))=3 report "switch destination good count" severity failure;
   assert snap(2240*p+2179 downto 2240*p+2176)="1000" report "switch analyzer completion" severity failure;
  end loop;
  for p in 0 to 2 loop assert sfp_counts(p)=3 report "missing SFP frames" severity failure;end loop;
  report "PASS stalled raw SFP outputs: nine byte-exact frames, stable valid/data, actual stalls on every port" severity note;
  reset<='1';wait for 2 ns;assert sv=x"00" report "stale snapshot after reset" severity failure;
  tick;reset<='0';for i in 0 to 8 loop tick;end loop;capture;
  for p in 0 to 7 loop assert unsigned(snap(2240*p+2179 downto 2240*p))=0 report "reset retained traffic or counters" severity failure;end loop;
  report "All tests completed." severity note;
  wait;
 end process;
 process begin wait for 500 us;assert false report "managed timeout" severity failure;end process;
end architecture;
