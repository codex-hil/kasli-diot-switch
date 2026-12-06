library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity fifo_trace_local_read_tb is end;
architecture test of fifo_trace_local_read_tb is
 signal clk:std_logic:='0';signal rst,req:std_logic:='0';signal mask:std_logic_vector(15 downto 0):=(others=>'0');
 signal tv,tw,te,tu,busy,done,valid,rejected:std_logic;signal count:natural range 0 to 64;signal nxt,mi:natural range 0 to 63;
 signal md,unsafe:std_logic_vector(255 downto 0);signal response:std_logic_vector(319 downto 0);signal error:std_logic_vector(1 downto 0);
begin
 clk<=not clk after 4 ns;
 trace:entity work.fifo_event_trace port map(clk,rst,mask,to_unsigned(166,16),to_unsigned(167,16),to_unsigned(0,16),to_unsigned(2,16),to_unsigned(3,32),x"0000",mi,md,tv,tw,te,tu,count,nxt,unsafe);
 reader:entity work.fifo_trace_row_reader port map(clk,rst,req,1,tv,tw,te,count,nxt,mi,md,busy,done,valid,rejected,error,response);
 process
 procedure step is begin wait until rising_edge(clk);wait for 1 ns;end;
 begin
 rst<='1';step;rst<='0';mask<=x"0001";step;mask<=x"0014";step;mask<=x"0000";
 assert tv='1' and tu='1' and count=2 severity failure;
 req<='1';step;req<='0';step;step;
 assert valid='1' and done='1' and error="00" severity failure;
 assert response(175 downto 160)=x"0014" and unsigned(response(63 downto 0))=1 severity failure;
 assert unsigned(response(79 downto 64))=166 and unsigned(response(95 downto 80))=167 severity failure;
 assert unsigned(response(261 downto 256))=1 and unsigned(response(268 downto 262))=2 severity failure;
 req<='1';step;req<='0';rst<='1';step;assert valid='0' and tv='0' and response=(response'range=>'0') severity failure;
 rst<='0';req<='1';step;req<='0';assert error="01" and valid='0' severity failure;
 report "All tests completed.";wait;
 end process;
end;
