library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;use ieee.std_logic_textio.all;use std.textio.all;use std.env.all;
entity kd11_control_tx_tb is end;
architecture tb of kd11_control_tx_tb is
 signal clk:std_logic:='0';signal reset:std_logic:='1';signal req,reqready,valid,ready:std_logic:='0';
 signal host:std_logic_vector(47 downto 0):=x"020000000099";signal lane:unsigned(2 downto 0):=to_unsigned(4,3);
 signal tid,gen:unsigned(31 downto 0):=(others=>'0');signal status,data:std_logic_vector(7 downto 0):=(others=>'0');
 signal snap:std_logic_vector(2239 downto 0):=(others=>'0');signal sent,rejected:unsigned(63 downto 0);
begin
 clk<=not clk after 4 ns;
 dut:entity work.kd11_control_tx port map(clk,reset,req,reqready,host,lane,tid,gen,status,snap,data,valid,ready,sent,rejected);
 process
  file f:text open read_mode is "reply-vectors.txt";variable l:line;variable b:std_logic_vector(7 downto 0);variable held:std_logic_vector(7 downto 0);
  procedure tick is begin wait until rising_edge(clk);wait for 1 ns;end;
 begin
  tick;reset<='0';tick;
  for n in 1 to 2 loop
   while reqready/='1' loop tick;end loop;
   tid<=to_unsigned(99+n,32);gen<=x"12345670"+to_unsigned(n,32);status<=std_logic_vector(to_unsigned(n-1,8));
   for i in 0 to 279 loop snap(8*i+7 downto 8*i)<=std_logic_vector(to_unsigned((i+n) mod 256,8));end loop;
   req<='1';tick;req<='0';snap<=(others=>'0');tid<=(others=>'0');
   readline(f,l);
   for i in 0 to 323 loop
    hread(l,b);assert valid='1' and data=b report "reply bytes/FCS mismatch" severity failure;
    if i mod 7=0 then
     held:=data;ready<='0';tick;tick;assert valid='1' and data=held report "stalled reply changed" severity failure;
    end if;
    ready<='1';tick;
   end loop;
   assert valid='0' and sent=n report "reply completion" severity failure;
   ready<='0';for i in 1 to 11 loop tick;assert reqready='0' report "short IFG" severity failure;end loop;tick;
  end loop;
  host<=(others=>'0');tid<=to_unsigned(1,32);req<='1';tick;req<='0';assert rejected=1 and valid='0' severity failure;
  reset<='1';tick;assert sent=0 and rejected=0 and valid='0' severity failure;
  report "PASS reply TX: two full snapshot frames, independent Python CRC, coherent latch, stalls, IFG, invalid host and reset" severity note;
  std.env.stop;wait;
 end process;
end architecture;
