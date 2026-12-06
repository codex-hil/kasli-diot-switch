library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity fifo_trace_ram_equivalence_tb is end;
architecture tb of fifo_trace_ram_equivalence_tb is
 signal clk:std_logic:='0';signal reset:std_logic:='1';
 signal mask,flags:std_logic_vector(15 downto 0):=(others=>'0');
 signal words:unsigned(15 downto 0):=(others=>'0');
 signal ordinal:unsigned(31 downto 0):=(others=>'0');
 signal idx:natural range 0 to 7:=0;
 signal d0,d1,u0,u1:std_logic_vector(255 downto 0);
 signal v0,v1,w0,w1,e0,e1,a0,a1:std_logic;
 signal c0,c1:natural range 0 to 8;signal n0,n1:natural range 0 to 7;
begin
 clk<=not clk after 5 ns;
 old_dut:entity work.fifo_event_trace_legacy generic map(8) port map(clk,reset,mask,words,words,words,words,ordinal,flags,idx,d0,v0,w0,e0,a0,c0,n0,u0);
 new_dut:entity work.fifo_event_trace generic map(8) port map(clk,reset,mask,words,words,words,words,ordinal,flags,idx,d1,v1,w1,e1,a1,c1,n1,u1);
 process
  procedure edge is begin
   wait until rising_edge(clk);wait for 1 ns;
   assert d0=d1 report "RAM read mismatch" severity failure;
   assert u0=u1 and v0=v1 and w0=w1 and e0=e1 and a0=a1 and c0=c1 and n0=n1 report "metadata mismatch" severity failure;
  end;
 begin
  edge;
  -- Immediate reject after reset: first read collides with pending final write.
  reset<='0';mask<=x"0014";idx<=0;edge;
  mask<=x"0000";edge;
  assert d1(175 downto 160)=x"0014" report "Missing first frozen row" severity failure;
  -- Reset coincident with pending write, then immediate new capture to same address.
  reset<='1';edge;reset<='0';mask<=x"0004";words<=to_unsigned(99,16);edge;
  reset<='1';mask<=x"0020";edge;
  assert d1=(d1'range=>'0') and c1=0 severity failure;
  reset<='0';mask<=x"0014";words<=to_unsigned(101,16);edge;
  mask<=x"0000";edge;assert unsigned(d1(79 downto 64))=101 severity failure;
  -- Sweep phase of reset assertion/release; wrap, freeze and all physical reads.
  for phase in 1 to 4 loop
   wait until falling_edge(clk);wait for phase*1 ns;reset<='1';edge;
   wait until falling_edge(clk);wait for phase*1 ns;reset<='0';
   for k in 0 to 18 loop
    ordinal<=to_unsigned(k,32);words<=to_unsigned(k+phase*100,16);
    flags<=std_logic_vector(to_unsigned(k,16));mask<=x"0020";idx<=k mod 8;edge;
   end loop;
   mask<=x"0014";ordinal<=to_unsigned(19,32);idx<=3;edge;
   mask<=x"0000";edge;
   assert d1(175 downto 160)=x"0014" report "Wrapped final row missing" severity failure;
   for k in 0 to 15 loop idx<=k mod 8;edge;end loop;
  end loop;
  report "All tests completed: legacy equivalence, pending reset, immediate capture, collision forwarding, wrapped rows,4reset phases." severity note;
  wait;
 end process;
end;
