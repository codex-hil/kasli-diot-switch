library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
use ieee.std_logic_textio.all;use std.textio.all;use std.env.all;
entity kd11_control_rx_tb is end;
architecture tb of kd11_control_rx_tb is
 signal clk:std_logic:='0';signal reset:std_logic:='1';signal data:std_logic_vector(7 downto 0):=x"00";
 signal dv,err,valid,ready:std_logic:='0';signal lane:unsigned(2 downto 0);signal tid:unsigned(31 downto 0);
 signal host:std_logic_vector(47 downto 0);signal cmd:std_logic_vector(255 downto 0);
 type counts_t is array(0 to 5) of unsigned(63 downto 0);signal c:counts_t;
begin
 clk<=not clk after 4 ns;
 dut:entity work.kd11_control_rx port map(clk,reset,data,dv,err,valid,ready,lane,tid,host,cmd,c(0),c(1),c(2),c(3),c(4),c(5));
 process
  file f:text open read_mode is "control-vectors.txt";variable l:line;variable consume,length,error:natural;
  type ints_t is array(0 to 5) of natural;variable expected:ints_t;variable b:std_logic_vector(7 downto 0);variable before:natural;
  procedure tick is begin wait until rising_edge(clk);wait for 1 ns;end;
 begin
  tick;reset<='0';tick;
  while not endfile(f) loop
   readline(f,l);read(l,length);read(l,error);read(l,consume);for i in 0 to 5 loop read(l,expected(i));end loop;
   readline(f,l);before:=to_integer(c(0));
   for j in 0 to length-1 loop
    hread(l,b);wait until falling_edge(clk);data<=b;dv<='1';if error=1 then err<='1';else err<='0';end if;tick;
    assert to_integer(c(0))=before report "early command commit" severity failure;
   end loop;
   wait until falling_edge(clk);dv<='0';err<='0';tick;
   for i in 0 to 5 loop assert c(i)=expected(i) report "control counter mismatch " & integer'image(i) severity failure;end loop;
   if valid='1' then
    assert lane=4 and host=x"020000000099" and cmd(7 downto 0)=x"01" and cmd(39 downto 8)=x"00000011" report "command corruption" severity failure;
   end if;
   if consume=1 then ready<='1';tick;ready<='0';end if;
   for j in 0 to 11 loop tick;end loop;
  end loop;
  reset<='1';tick;assert valid='0' and c(0)=0 severity failure;
  report "PASS control RX 18 cases: complete FCS, replay/busy, truncation/oversize, preamble, PHY error, header and reset" severity note;
  std.env.stop;wait;
 end process;
end architecture;
