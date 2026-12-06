library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity fifo_trace_session_guard_tb is end;
architecture test of fifo_trace_session_guard_tb is
 signal clk,gr,sr,req,busy,valid,rejected,full:std_logic:='0';signal runclock:boolean:=true;
 signal token:std_logic_vector(63 downto 0);
begin
 clk<=not clk after 5 ns when runclock else '0';
 dut:entity work.fifo_trace_session_guard port map(clk,gr,sr,req,busy,valid,rejected,full,token);
 process
 procedure step is begin wait until rising_edge(clk);wait for 1 ns;end;
 begin
 gr<='1';wait for 2 ns;assert valid='0' and unsigned(token)=0 severity failure;
 wait for 10 ns;gr<='0';req<='1';step;assert rejected='1' and valid='0' severity failure;
 req<='0';step;step;req<='1';step;req<='0';assert valid='1' and unsigned(token)=1 severity failure;
 busy<='1';req<='1';step;req<='0';assert rejected='1' and unsigned(token)=1 and valid='1' severity failure;busy<='0';
 -- Short asynchronous source reset while management clock stopped must stick.
 wait until falling_edge(clk);runclock<=false;wait for 1 ns;sr<='1';wait for 1 ns;
 assert valid='0' and unsigned(token)=1 severity failure;sr<='0';wait for 20 ns;
 assert valid='0' and unsigned(token)=1 severity failure;runclock<=true;step;step;step;
 assert valid='0' report "Session silently resumed after source reset" severity failure;
 req<='1';step;req<='0';assert valid='1' and unsigned(token)=2 severity failure;
 sr<='1';req<='1';step;assert valid='0' and rejected='1' and unsigned(token)=2 severity failure;
 req<='0';sr<='0';step;step;step;req<='1';step;req<='0';assert valid='1' and unsigned(token)=3 severity failure;
 gr<='1';wait for 1 ns;assert valid='0' and unsigned(token)=0 severity failure;
 report "All tests completed.";wait;
 end process;
end;
