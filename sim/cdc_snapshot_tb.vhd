library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
entity cdc_snapshot_tb is end;
architecture tb of cdc_snapshot_tb is
 signal sc,dc:std_logic:='0';signal sr,dr:std_logic:='1';signal rst:std_logic:='1';
 signal data,result:std_logic_vector(63 downto 0):=(others=>'0');
 signal update:std_logic:='0';signal seen:natural:=0;
begin
 process begin wait for 3.7 ns;if sr='1' then sc<=not sc;end if;end process;
 process begin wait for 6.3 ns;if dr='1' then dc<=not dc;end if;end process;
 u:entity work.cdc_snapshot generic map(WIDTH=>64)
 port map(sc,dc,rst,update,data,result);
 process(sc,rst) variable n:unsigned(31 downto 0):=(others=>'0');
 begin if rst='1' then n:=(others=>'0');data<=(others=>'0');update<='0';
 elsif rising_edge(sc) then n:=n+1;data<=std_logic_vector((not n)&n);update<='1';end if;end process;
 process(dc,rst) variable previous:unsigned(31 downto 0):=(others=>'0');
 begin if rst='1' then previous:=(others=>'0');seen<=0;
 elsif rising_edge(dc) and result/=x"0000000000000000" then
  assert result(63 downto 32)=not result(31 downto 0) report "Torn snapshot" severity failure;
  assert unsigned(result(31 downto 0))>=previous report "Snapshot replay" severity failure;
  if unsigned(result(31 downto 0))/=previous then seen<=seen+1;end if;
  previous:=unsigned(result(31 downto 0));
 end if;end process;
 process variable held:std_logic_vector(63 downto 0);
 begin wait for 100 ns;rst<='0';wait for 20 us;assert seen>100 severity failure;
 dr<='0';wait for 5 us;dr<='1';wait for 10 us;
 sr<='0';wait for 1 us;held:=result;wait for 2 us;assert result=held severity failure;
 rst<='1';wait for 1 ns;assert result=x"0000000000000000" severity failure;
 wait for 100 ns;rst<='0';wait for 300 ns;sr<='1';wait for 10 us;assert seen>50 severity failure;
 dr<='0';rst<='1';wait for 1 ns;assert result=x"0000000000000000" severity failure;
 wait for 100 ns;rst<='0';wait for 300 ns;dr<='1';wait for 10 us;assert seen>50 severity failure;
 report "All tests completed.";wait;
 end process;
end;
