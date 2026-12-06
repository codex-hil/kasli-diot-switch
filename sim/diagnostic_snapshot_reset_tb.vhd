library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;use std.env.all;
entity diagnostic_snapshot_reset_tb is end;
architecture tb of diagnostic_snapshot_reset_tb is
 signal src,dst:std_logic:='0';signal src_run,dst_run:boolean:=true;signal reset:std_logic:='1';signal request:std_logic:='0';
 signal value:std_logic_vector(2239 downto 0):=(others=>'1');
 type values_t is array(0 to 1) of std_logic_vector(2239 downto 0);signal result:values_t;
 type generations_t is array(0 to 1) of std_logic_vector(31 downto 0);signal generation:generations_t;
 signal busy,valid,completed:std_logic_vector(1 downto 0);
begin
 process begin wait for 4 ns;if src_run then src<=not src;else src<='0';end if;end process;
 process begin wait for 7 ns;if dst_run then dst<=not dst;else dst<='0';end if;end process;
 modes:for p in 0 to 1 generate
  dut:entity work.diagnostic_snapshot generic map(WIDTH=>2240,RESET_HELD=>p=0)
   port map(src,dst,reset,value,request,busy(p),valid(p),completed(p),generation(p),result(p));
 end generate;
 process
  procedure tick is begin wait until rising_edge(dst);wait for 1 ns;end;
  procedure capture is begin
   loop tick;exit when busy="00";end loop;
   request<='1';tick;request<='0';
   loop tick;exit when valid="11" and busy="00";end loop;
   assert result(0)=value and result(1)=value report "torn/stale snapshot" severity failure;
  end;
 begin
  wait for 30 ns;reset<='0';capture;assert generation(0)=x"00000001" and generation(1)=x"00000001" severity failure;
  src_run<=false;dst_run<=false;wait for 40 ns;reset<='1';wait for 1 ns;
  assert valid="00" and completed="00" and result(0)=(result(0)'range=>'0') and result(1)=(result(1)'range=>'0') report "stopped-clock reset did not invalidate" severity failure;
  value<=(others=>'0');value(31 downto 0)<=x"12345678";wait for 30 ns;reset<='0';dst_run<=true;
  loop tick;exit when busy="00";end loop;request<='1';tick;request<='0';
  for i in 1 to 20 loop tick;assert valid="00" report "stopped source returned stale data" severity failure;end loop;
  src_run<=true;loop tick;exit when valid="11";end loop;
  assert result(0)=value and result(1)=value and generation(0)=x"00000001" and generation(1)=x"00000001" severity failure;
  -- Cancel an in-flight transfer while destination is stopped, then resume fresh.
  value<=(others=>'1');request<='1';tick;request<='0';dst_run<=false;wait for 100 ns;
  reset<='1';wait for 1 ns;assert valid="00" severity failure;
  value<=(others=>'0');value(2239 downto 2208)<=x"DEADBEEF";wait for 30 ns;reset<='0';dst_run<=true;
  capture;assert generation(0)=x"00000001" and generation(1)=x"00000001" severity failure;
  report "PASS wide snapshot reset modes: coherent2240bits, stopped clocks invalidate, no stale completion, cancelled transfer and fresh generation" severity note;
  std.env.stop;wait;
 end process;
 process begin wait for 20 us;assert false report "snapshot reset timeout" severity failure;end process;
end architecture;
