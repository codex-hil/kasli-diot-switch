library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;use ieee.std_logic_textio.all;use std.textio.all;
entity kd11_diagnostic_system_tb is end;
architecture tb of kd11_diagnostic_system_tb is
 signal clk,rxclk,txclk:std_logic:='0';signal reset:std_logic:='1';signal lc:std_logic_vector(7 downto 0):=(others=>'0');
 signal rxcl,txcl:std_logic_vector(2 downto 0);signal rd,td:std_logic_vector(23 downto 0):=(others=>'0');signal rv,re,tv:std_logic_vector(2 downto 0):="000";
 type counts_t is array(0 to 2) of natural;signal frames:counts_t:=(others=>0);
begin
 clk<=not clk after 4 ns;rxclk<=not rxclk after 5 ns;txclk<=not txclk after 6 ns;
 rxcl<=(others=>rxclk);txcl<=(others=>txclk);lanes:for p in 0 to 7 generate lc(p)<=not lc(p) after (4+p)*1 ns;end generate;
 dut:entity work.kd11_diagnostic_system port map(clk,reset,lc,rxcl,txcl,"111","111",rd,rv,re,td,tv,"111",'0','0','0',(others=>'0'),x"00000000","1111",open,open,open);
 monitors:for p in 0 to 2 generate
  process(txclk)
   file f:text;variable row:line;variable idx:natural:=0;variable initialized:boolean:=false;
  begin if rising_edge(txclk) and reset='0' then
   if not initialized then file_open(f,"sfp" & integer'image(p) & ".txt",write_mode);file_close(f);initialized:=true;end if;
   if tv(p)='1' then hwrite(row,td(8*p+7 downto 8*p));write(row,string'(" "));idx:=idx+1;
   elsif idx/=0 then assert idx=72 or (p=0 and idx=324) report "bad output frame" severity failure;file_open(f,"sfp" & integer'image(p) & ".txt",append_mode);writeline(f,row);file_close(f);idx:=0;frames(p)<=frames(p)+1;end if;
  end if;end process;
 end generate;
 process
  file f:text open read_mode is "commands.txt";variable row:line;variable b:std_logic_vector(7 downto 0);
 begin
  wait for 40 ns;reset<='0';wait for 100 us;
  for n in 1 to 3 loop
   readline(f,row);
   for j in 0 to 71 loop hread(row,b);wait until falling_edge(rxclk);rd(7 downto 0)<=b;rv(0)<='1';end loop;
   wait until falling_edge(rxclk);rv(0)<='0';
   if n=2 then wait for 60 us;else wait for 15 us;end if;
  end loop;
  wait for 10 us;
  assert frames(0)=6 and frames(1)=3 and frames(2)=3 report "output conservation/control leak" severity failure;
  report "PASS diagnostic composition: management filtered, three replies plus data on SFP0, data only on other SFPs" severity note;
  report "All tests completed." severity note;wait;
 end process;
 process begin wait for 400 us;assert false report "diagnostic timeout" severity failure;end process;
end architecture;
