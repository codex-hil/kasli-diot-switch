-- Management-clock session token, separate from local-reader generation.
-- Source reset asynchronously invalidates session even with stopped clocks.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity fifo_trace_session_guard is
 port(clk,global_reset,source_reset,begin_session,transfer_busy:in std_logic;
      session_valid,rejected,exhausted:out std_logic;
      session_token:out std_logic_vector(63 downto 0));
end;
architecture rtl of fifo_trace_session_guard is
 signal release_reset:std_logic_vector(1 downto 0):="11";
 signal dirty:std_logic:='1';
 signal token:unsigned(63 downto 0):=(others=>'0');
 signal full:std_logic:='0';
 signal admit:std_logic;
 attribute ASYNC_REG:string;
 attribute ASYNC_REG of release_reset:signal is "TRUE";
begin
 session_token<=std_logic_vector(token);exhausted<=full;
 session_valid<='1' when dirty='0' and token/=0 and full='0' else '0';
 admit<='1' when begin_session='1' and transfer_busy='0' and release_reset(1)='0' and full='0' and token/=(token'range=>'1') else '0';
 process(clk,global_reset,source_reset)
 begin
  if global_reset='1' or source_reset='1' then release_reset<="11";
  elsif rising_edge(clk) then release_reset<=release_reset(0)&'0';end if;
 end process;
 process(clk,global_reset,source_reset)
 begin
  if global_reset='1' or source_reset='1' then dirty<='1';
  elsif rising_edge(clk) then if admit='1' then dirty<='0';end if;end if;
 end process;
 -- This counter has ONLY global reset; local source reset must not reuse tokens.
 process(clk,global_reset)
 begin
  if global_reset='1' then token<=(others=>'0');full<='0';rejected<='0';
  elsif rising_edge(clk) then
   rejected<='0';
   if begin_session='1' then
    if admit='1' then token<=token+1;
    else rejected<='1';if token=(token'range=>'1') then full<='1';end if;end if;
   end if;
  end if;
 end process;
end;
