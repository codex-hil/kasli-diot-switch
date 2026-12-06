library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity fifo_trace_transport_tb is end;
architecture test of fifo_trace_transport_tb is
 signal sc,dc,gr,sr,sv,req,busy,done,valid,rejected,tv:std_logic:='0';signal runsource:boolean:=true;
 signal token:std_logic_vector(63 downto 0):=x"0000000000000001";
 signal idx,mi:natural range 0 to 63:=0;signal md:std_logic_vector(255 downto 0):=(others=>'0');
 signal err:std_logic_vector(2 downto 0);signal response:std_logic_vector(447 downto 0);
begin
 sc<=not sc after 7 ns when runsource else '0';dc<=not dc after 5 ns;
 dut:entity work.fifo_trace_transport generic map(TIMEOUT_CYCLES=>64)
 port map(sc,dc,gr,sr,sv,token,req,idx,tv,'0','0',4,4,mi,md,busy,done,valid,rejected,err,response);
 process(sc) begin if rising_edge(sc) then md<=(others=>'0');md(31 downto 0)<=std_logic_vector(to_unsigned(mi+1000,32));end if;end process;
 process
 procedure step is begin wait until rising_edge(dc);wait for 1 ns;end;
 procedure settle(n:natural) is begin for j in 1 to n loop step;end loop;end;
 procedure ask(i:natural) is begin idx<=i;req<='1';step;req<='0';end;
 procedure finish is variable seen:boolean:=false;begin
  for j in 1 to 80 loop step;if done='1' then seen:=true;exit;end if;end loop;
  assert seen report "No bounded completion" severity failure;
 end;
 begin
 gr<='1';wait for 21 ns;gr<='0';settle(8);
 ask(0);assert done='1' and err="001" and valid='0' severity failure;
 sv<='1';tv<='1';ask(3);idx<=0;req<='1';step;req<='0';assert rejected='1' severity failure;finish;
 assert valid='1' and err="000" and unsigned(response(31 downto 0))=1003 and unsigned(response(325 downto 320))=3 and response(423 downto 360)=token severity failure;
 settle(10);wait until falling_edge(sc);runsource<=false;ask(2);finish;
 assert valid='0' and err="010" severity failure;
 runsource<=true;settle(80);assert valid='0' report "Late timed-out response became valid" severity failure;
 ask(1);finish;assert valid='1' and unsigned(response(31 downto 0))=1001 severity failure;
 tv<='0';ask(0);finish;assert valid='0' and err="011" severity failure;tv<='1';
 ask(0);sv<='0';step;assert done='1' and valid='0' and err="101" severity failure;
 sr<='1';wait for 1 ns;assert valid='0' severity failure;sr<='0';token<=x"0000000000000002";sv<='1';settle(10);
 ask(2);finish;assert valid='1' and unsigned(response(31 downto 0))=1002 and response(423 downto 360)=token severity failure;
 ask(3);sr<='1';wait for 1 ns;
 assert valid='0' and done='0' and response=(response'range=>'0') report "Reset did not abort pending response" severity failure;
 sr<='0';token<=x"0000000000000003";settle(10);ask(0);finish;
 assert valid='1' and unsigned(response(31 downto 0))=1000 and response(423 downto 360)=token severity failure;
 report "All tests completed.";wait;
 end process;
end;
