library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity fifo_event_trace_tb is end;
architecture tb of fifo_event_trace_tb is
 signal clk:std_logic:='0';signal reset:std_logic:='1';
 signal ordinal:unsigned(31 downto 0):=to_unsigned(42,32);
 signal mask:std_logic_vector(15 downto 0):=(others=>'0');
 signal idx:natural range 0 to 7:=0;signal count:natural range 0 to 8;signal cursor:natural range 0 to 7;
 signal data,unsafe:std_logic_vector(255 downto 0);signal valid,wrap,expired,uv:std_logic;
begin
 clk<=not clk after 5 ns;
 dut:entity work.fifo_event_trace generic map(DEPTH=>8) port map(clk,reset,mask,to_unsigned(134,16),to_unsigned(135,16),to_unsigned(0,16),to_unsigned(3,16),ordinal,x"0020",idx,data,valid,wrap,expired,uv,count,cursor,unsafe);
 process
  procedure step(m:std_logic_vector(15 downto 0)) is
  begin mask<=m;wait until rising_edge(clk);wait for 1 ns;end;
  variable frozen_row:std_logic_vector(255 downto 0);
 begin
  step(x"0000");reset<='0';step(x"0000");assert count=0 and valid='0' and data=x"0000000000000000000000000000000000000000000000000000000000000000" severity failure;
  for i in 1 to 12 loop step(x"0020");end loop;
  assert count=8 and wrap='1' and cursor=4 severity failure;
  step(x"0030"); -- first unsafe and returned credit on SAME edge
  assert uv='0' and valid='0' severity failure;
  step(x"0008"); -- discarded by revert
  step(x"0004"); -- metadata rejection without unsafe candidate
  assert valid='1' and uv='0' and cursor=7 severity failure;
  idx<=7;step(x"0000");assert unsigned(data(63 downto 0))=8 severity failure;
  idx<=6;step(x"0000");assert unsigned(data(63 downto 0))=15 and data(175 downto 160)=x"0004" severity failure;
  reset<='1';step(x"0000");reset<='0';
  step(x"0030");step(x"0014"); -- first unsafe/reject coincident; earlier candidate retained
  assert valid='1' and uv='1' and count=2 severity failure;
  assert unsigned(unsafe(63 downto 0))=0 and unsafe(175 downto 160)=x"0030" severity failure;
  assert unsigned(unsafe(79 downto 64))=134 and unsigned(unsafe(95 downto 80))=135 severity failure;
  idx<=1;step(x"0000");frozen_row:=data;
  assert data(175 downto 160)=x"0014" and unsigned(data(63 downto 0))=1 severity failure;
  assert data(255 downto 192)=x"0000000000000000" severity failure;
  step(x"0020");assert data=frozen_row and count=2 and cursor=2 severity failure;
  idx<=2;step(x"0000");assert data=(data'range=>'0') severity failure;
  reset<='1';step(x"0000");assert valid='0' and uv='0' and count=0 and wrap='0' severity failure;
  reset<='0';step(x"0014");assert valid='1' and uv='1' and count=1 severity failure;
  assert unsafe(175 downto 160)=x"0014" and unsigned(unsafe(63 downto 0))=0 severity failure;
  reset<='1';step(x"0000");reset<='0';ordinal<=(others=>'1');step(x"0001");
  ordinal<=(others=>'0');step(x"0004");assert expired='1' and valid='0' and uv='0' and count=1 severity failure;
  step(x"0014");assert expired='1' and valid='0' and data=(data'range=>'0') severity failure;
  reset<='1';step(x"0000");reset<='0';step(x"0014");idx<=0;step(x"0000");
  assert expired='0' and valid='1' and data(175 downto 160)=x"0014" severity failure;
  reset<='1';step(x"0000");assert valid='0' and data=(data'range=>'0') and count=0 severity failure;
  report "All tests completed." severity note;wait;
 end process;
end;
