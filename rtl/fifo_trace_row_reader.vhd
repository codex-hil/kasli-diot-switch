-- Local-clock coherent row response, no CDC/CSR. Caller supplies synchronous RAM.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity fifo_trace_row_reader is
 port(clk,reset,request:in std_logic;
      requested_index:in natural range 0 to 63;
      trace_valid,trace_wrapped,trace_expired:in std_logic;
      trace_count:in natural range 0 to 64;
      trace_next:in natural range 0 to 63;
      memory_index:out natural range 0 to 63:=0;
      memory_data:in std_logic_vector(255 downto 0);
      busy,done,valid,rejected:out std_logic:='0';
      error:out std_logic_vector(1 downto 0):="00";
      response:out std_logic_vector(319 downto 0):=(others=>'0'));
end;
architecture rtl of fifo_trace_row_reader is
 type state_t is (IDLE,WAIT_RAM,CAPTURE);
 signal state:state_t:=IDLE;
 signal idx,nxt:natural range 0 to 63:=0;
 signal count:natural range 0 to 64:=0;
 signal wrapped:std_logic:='0';
 signal generation:unsigned(31 downto 0):=(others=>'0');
begin
 memory_index<=idx;
 busy<='0' when state=IDLE else '1';
 process(clk)
  variable row:std_logic_vector(319 downto 0);
 begin
  if rising_edge(clk) then
   done<='0';rejected<='0';
   if reset='1' then
    state<=IDLE;idx<=0;nxt<=0;count<=0;wrapped<='0';generation<=(others=>'0');valid<='0';error<="00";response<=(others=>'0');
   else
    if request='1' and state/=IDLE then rejected<='1';end if;
    case state is
     when IDLE =>
      if request='1' then
       valid<='0';error<="00";response<=(others=>'0');
       if trace_valid/='1' or trace_expired/='0' or trace_count=0 then done<='1';error<="01";
       elsif trace_wrapped/='1' and requested_index>=trace_count then done<='1';error<="10";
       else idx<=requested_index;nxt<=trace_next;count<=trace_count;wrapped<=trace_wrapped;state<=WAIT_RAM;end if;
      end if;
     when WAIT_RAM | CAPTURE =>
      if trace_valid/='1' or trace_expired/='0' or trace_count/=count or trace_next/=nxt or trace_wrapped/=wrapped then
       state<=IDLE;done<='1';valid<='0';error<="11";response<=(others=>'0');
      elsif state=WAIT_RAM then state<=CAPTURE;
      else
       row:=(others=>'0');row(255 downto 0):=memory_data;
       row(261 downto 256):=std_logic_vector(to_unsigned(idx,6));
       row(268 downto 262):=std_logic_vector(to_unsigned(count,7));
       row(274 downto 269):=std_logic_vector(to_unsigned(nxt,6));
       row(275):=wrapped;row(277):='1';row(319 downto 288):=std_logic_vector(generation+1);
       generation<=generation+1;response<=row;valid<='1';done<='1';error<="00";state<=IDLE;
      end if;
    end case;
   end if;
  end if;
 end process;
end;
