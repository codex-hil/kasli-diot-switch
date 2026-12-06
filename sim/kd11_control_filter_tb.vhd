library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;use ieee.std_logic_textio.all;use std.textio.all;use std.env.all;
entity kd11_control_filter_tb is end;
architecture tb of kd11_control_filter_tb is
 signal clk:std_logic:='0';signal reset:std_logic:='1';signal di,dout:std_logic_vector(7 downto 0):=(others=>'0');
 signal vi,ei,vo,eo:std_logic:='0';signal dropped,forwarded:unsigned(63 downto 0);signal observed:natural:=0;
begin
 clk<=not clk after 4 ns;
 dut:entity work.kd11_control_filter port map(clk,reset,di,vi,ei,dout,vo,eo,dropped,forwarded);
 process(clk)
  file f:text open read_mode is "data-vectors.txt";variable row:line;variable b:std_logic_vector(7 downto 0);variable idx:natural:=0;
 begin if rising_edge(clk) and reset='0' then
  if vo='1' then
   if idx=0 then assert not endfile(f) report "control prefix leaked" severity failure;readline(f,row);end if;
   hread(row,b);assert dout=b report "filtered data mismatch" severity failure;
   if idx=20 then assert eo='1' report "error sideband lost" severity failure;else assert eo='0' severity failure;end if;
   idx:=idx+1;
  elsif idx/=0 then assert idx=72 report "truncated filtered frame" severity failure;idx:=0;observed<=observed+1;end if;
 end if;end process;
 process
  file f:text open read_mode is "input-vectors.txt";variable row:line;variable b:std_logic_vector(7 downto 0);
  procedure tick is begin wait until rising_edge(clk);wait for 1 ns;end;
 begin
  tick;reset<='0';tick;
  for frame in 0 to 3 loop
   readline(f,row);
   for i in 0 to 71 loop
    hread(row,b);wait until falling_edge(clk);di<=b;vi<='1';
    if frame mod 2=1 and i=20 then ei<='1';else ei<='0';end if;
   end loop;
   wait until falling_edge(clk);vi<='0';ei<='0';for i in 1 to 12 loop tick;end loop;
  end loop;
  for i in 1 to 30 loop tick;end loop;
  assert observed=2 and dropped=2 and forwarded=2 report "filter conservation" severity failure;
  reset<='1';tick;assert vo='0' and dropped=0 and forwarded=0 severity failure;
  report "PASS RX filter: no reserved-MAC prefix leakage, exact data/error forwarding, minimum input IFG and reset" severity note;
  std.env.stop;wait;
 end process;
end architecture;
