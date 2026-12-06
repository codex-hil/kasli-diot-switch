library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity fifo_trace_session_snapshot_tb is end;
architecture test of fifo_trace_session_snapshot_tb is
 signal sc,dc,gr,sr,rst,begin_s,request,busy,fresh,complete,sv,rejected,full:std_logic:='0';
 signal runsource:boolean:=true;signal token:std_logic_vector(63 downto 0);
 signal generation:std_logic_vector(31 downto 0);signal data:std_logic_vector(63 downto 0);
begin
 sc<=not sc after 7 ns when runsource else '0';dc<=not dc after 5 ns;rst<=gr or sr;
 guard:entity work.fifo_trace_session_guard port map(dc,gr,sr,begin_s,busy,sv,rejected,full,token);
 mailbox:entity work.diagnostic_snapshot generic map(WIDTH=>64) port map(sc,dc,rst,x"0123456789abcdef",request,busy,fresh,complete,generation,data);
 process
 procedure step is begin wait until rising_edge(dc);wait for 1 ns;end;
 procedure settle is begin for j in 1 to 5 loop step;end loop;end;
 procedure new_session is begin begin_s<='1';step;begin_s<='0';assert sv='1' severity failure;end;
 begin
 gr<='1';wait for 21 ns;gr<='0';settle;new_session;
 request<='1';step;request<='0';
 for j in 1 to 20 loop step;exit when complete='1';end loop;
 assert fresh='1' and sv='1' and data=x"0123456789abcdef" and unsigned(generation)=1 and unsigned(token)=1 severity failure;
 wait until falling_edge(sc);runsource<=false;sr<='1';wait for 1 ns;
 assert fresh='0' and sv='0' severity failure;sr<='0';settle;
 assert sv='0' and unsigned(token)=1 severity failure;new_session;assert unsigned(token)=2 severity failure;
 request<='1';step;request<='0';
 for j in 1 to 20 loop step;assert complete='0' and fresh='0' severity failure;end loop;
 assert busy='1' report "Stopped source unexpectedly acknowledged" severity failure;
 begin_s<='1';step;begin_s<='0';assert rejected='1' and unsigned(token)=2 severity failure;
 sr<='1';wait for 1 ns;assert sv='0' and fresh='0' severity failure;
 sr<='0';runsource<=true;settle;settle;new_session;assert unsigned(token)=3 severity failure;
 request<='1';step;request<='0';for j in 1 to 20 loop step;exit when complete='1';end loop;
 assert sv='1' and fresh='1' and unsigned(generation)=1 and data=x"0123456789abcdef" severity failure;
 report "All tests completed.";wait;
 end process;
end;
