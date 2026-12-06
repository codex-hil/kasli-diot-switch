library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.env.all;
entity virtual_port_control_tb is end;
architecture tb of virtual_port_control_tb is
 signal clk:std_logic:='0';signal reset:std_logic:='1';signal valid,ready,gb,aa,ab,s,t,a,d:std_logic:='0';
 signal command:std_logic_vector(255 downto 0):=(others=>'0');
 signal run,count,period,bad:unsigned(31 downto 0);signal size:unsigned(15 downto 0);
 signal dst:std_logic_vector(47 downto 0);signal mask:std_logic_vector(10 downto 0);
 signal ac,rc:unsigned(63 downto 0);
 function config(op:natural) return std_logic_vector is
 variable x:std_logic_vector(255 downto 0):=(others=>'0');
 begin
  x(7 downto 0):=std_logic_vector(to_unsigned(op,8));x(39 downto 8):=x"12345678";
  x(71 downto 40):=x"00000003";x(103 downto 72):=x"00000054";
  x(151 downto 136):=x"003C";x(199 downto 152):=x"025650000001";x(200):='1';return x;
 end;
begin
 clk<=not clk after 4 ns;
 dut:entity work.virtual_port_control port map(clk,reset,command,valid,ready,gb,aa,ab,s,t,a,d,run,count,period,bad,size,dst,mask,ac,rc);
 process
  procedure tick is begin wait until rising_edge(clk);wait for 1 ns;end;
  procedure send(x:std_logic_vector) is begin
   loop wait until falling_edge(clk);exit when ready='1';end loop;command<=x;valid<='1';tick;valid<='0';command<=(others=>'1');
   for i in 1 to 3 loop tick;end loop;
  end;
  variable x:std_logic_vector(255 downto 0);
 begin
  tick;reset<='0';tick;assert s='0' and a='0' and ac=0 and rc=0 severity failure;
  send(config(1));assert s='1' and run=x"12345678" and count=3 and size=60 and ready='0' severity failure;
  tick;assert s='0' and ready='1' severity failure;
  gb<='1';send(config(1));assert s='0' and rc=1 severity failure;gb<='0';
  send(config(3));assert a='1' and mask="00000000001" severity failure;
  aa<='1';send(config(3));assert a='0' and rc=2 severity failure;aa<='0';
  x:=(others=>'0');x(7 downto 0):=x"02";send(x);assert t='1' severity failure;
  x(7 downto 0):=x"04";send(x);assert d='1' severity failure;
  x:=config(1);x(255):='1';send(x);assert s='0' and rc=3 severity failure;
  x:=config(1);x(103 downto 72):=(others=>'0');send(x);assert rc=4 severity failure;
  x:=(others=>'0');send(x);assert rc=5 severity failure;
  assert ac=4 severity failure;
  -- Product boundaries and high-half operands must not bypass the finite budget.
  x:=config(1);x(71 downto 40):=std_logic_vector(to_unsigned(1000000,32));x(103 downto 72):=std_logic_vector(to_unsigned(2000,32));send(x);assert s='1' and ac=5 severity failure;
  x(103 downto 72):=std_logic_vector(to_unsigned(2001,32));send(x);assert s='0' and rc=6 severity failure;
  x:=config(1);x(103 downto 72):=x"80000000";send(x);assert s='0' and rc=7 severity failure;

  reset<='1';tick;assert ac=0 and rc=0 and s='0' and a='0' severity failure;
  report "PASS lane command decode: valid operations, busy refusal, reserved bits, invalid period, pulses and reset" severity note;
  std.env.stop;wait;
 end process;
 process begin wait for 10 us;assert false report "control timeout" severity failure;end process;
end architecture;
