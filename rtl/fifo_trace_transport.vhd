-- One outstanding management request. Existing held-data mailboxes each way.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity fifo_trace_transport is
 generic(TIMEOUT_CYCLES:positive:=256);
 port(src_clk,dst_clk,global_reset,source_reset:in std_logic;
      session_valid:in std_logic;session_token:in std_logic_vector(63 downto 0);
      request:in std_logic;requested_index:in natural range 0 to 63;
      trace_valid,trace_wrapped,trace_expired:in std_logic;
      trace_count:in natural range 0 to 64;trace_next:in natural range 0 to 63;
      memory_index:out natural range 0 to 63;memory_data:in std_logic_vector(255 downto 0);
      busy,done,valid,rejected:out std_logic;
      error:out std_logic_vector(2 downto 0);
      response:out std_logic_vector(447 downto 0));
end;
architecture rtl of fifo_trace_transport is
 signal rst:std_logic;signal sr,dr:std_logic_vector(1 downto 0):="11";
 signal cmd_sent,cmd_received:std_logic_vector(103 downto 0):=(others=>'0');
 signal reply_sent,reply_received:std_logic_vector(447 downto 0):=(others=>'0');
 signal cmd_update,reply_update,pending,reading:std_logic:='0';
 signal transaction,last_source,active_source:unsigned(31 downto 0):=(others=>'0');
 signal token,source_token:std_logic_vector(63 downto 0):=(others=>'0');
 signal idx,source_index:natural range 0 to 63:=0;
 signal timer:natural range 0 to TIMEOUT_CYCLES:=0;
 signal local_req,local_busy,local_done,local_valid,local_rejected:std_logic:='0';
 signal local_error:std_logic_vector(1 downto 0);signal local_row:std_logic_vector(319 downto 0);
 attribute ASYNC_REG:string;
 attribute ASYNC_REG of sr,dr:signal is "TRUE";
begin
 rst<=global_reset or source_reset;busy<=pending or dr(1);
 process(src_clk,rst) begin if rst='1' then sr<="11";elsif rising_edge(src_clk) then sr<=sr(0)&'0';end if;end process;
 process(dst_clk,rst) begin if rst='1' then dr<="11";elsif rising_edge(dst_clk) then dr<=dr(0)&'0';end if;end process;
 command_box:entity work.cdc_snapshot generic map(WIDTH=>104) port map(dst_clk,src_clk,rst,cmd_update,cmd_sent,cmd_received);
 reply_box:entity work.cdc_snapshot generic map(WIDTH=>448) port map(src_clk,dst_clk,rst,reply_update,reply_sent,reply_received);
 reader:entity work.fifo_trace_row_reader port map(src_clk,sr(1),local_req,source_index,trace_valid,trace_wrapped,trace_expired,trace_count,trace_next,memory_index,memory_data,local_busy,local_done,local_valid,local_rejected,local_error,local_row);
 process(src_clk,sr)
  variable packet:std_logic_vector(447 downto 0);
 begin
  if sr(1)='1' then
   last_source<=(others=>'0');active_source<=(others=>'0');source_token<=(others=>'0');source_index<=0;reading<='0';local_req<='0';reply_update<='0';reply_sent<=(others=>'0');
  elsif rising_edge(src_clk) then
   local_req<='0';reply_update<='0';
   if reading='0' then
    if unsigned(cmd_received(95 downto 64))/=0 and unsigned(cmd_received(95 downto 64))/=last_source then
     last_source<=unsigned(cmd_received(95 downto 64));active_source<=unsigned(cmd_received(95 downto 64));source_token<=cmd_received(63 downto 0);
     source_index<=to_integer(unsigned(cmd_received(101 downto 96)));local_req<='1';reading<='1';
    end if;
   elsif local_done='1' then
    packet:=(others=>'0');packet(319 downto 0):=local_row;
    packet(325 downto 320):=std_logic_vector(to_unsigned(source_index,6));packet(327 downto 326):=local_error;
    packet(359 downto 328):=std_logic_vector(active_source);packet(423 downto 360):=source_token;
    reply_sent<=packet;reply_update<='1';reading<='0';
   end if;
  end if;
 end process;
 process(dst_clk,dr)
  variable command:std_logic_vector(103 downto 0);
 begin
  if dr(1)='1' then
   pending<='0';transaction<=(others=>'0');token<=(others=>'0');idx<=0;timer<=0;cmd_update<='0';cmd_sent<=(others=>'0');done<='0';valid<='0';rejected<='0';error<="000";response<=(others=>'0');
  elsif rising_edge(dst_clk) then
   cmd_update<='0';done<='0';rejected<='0';
   if pending='1' then
    if request='1' then rejected<='1';end if;
    if session_valid/='1' or session_token/=token then pending<='0';done<='1';valid<='0';error<="101";response<=(others=>'0');
    elsif unsigned(reply_received(359 downto 328))=transaction and reply_received(423 downto 360)=token and to_integer(unsigned(reply_received(325 downto 320)))=idx then
     pending<='0';done<='1';response<=reply_received;
     if reply_received(327 downto 326)="00" and reply_received(277)='1' then valid<='1';error<="000";
     else valid<='0';error<="011";end if;
    elsif timer=TIMEOUT_CYCLES-1 then pending<='0';done<='1';valid<='0';error<="010";response<=(others=>'0');
    else timer<=timer+1;end if;
   elsif request='1' then
    valid<='0';response<=(others=>'0');error<="000";
    if session_valid/='1' or unsigned(session_token)=0 or transaction=(transaction'range=>'1') then done<='1';error<="001";
    else
     transaction<=transaction+1;token<=session_token;idx<=requested_index;timer<=0;pending<='1';
     command:=(others=>'0');command(63 downto 0):=session_token;command(95 downto 64):=std_logic_vector(transaction+1);command(101 downto 96):=std_logic_vector(to_unsigned(requested_index,6));
     cmd_sent<=command;cmd_update<='1';
    end if;
   elsif session_valid/='1' or session_token/=token then valid<='0';response<=(others=>'0');end if;
  end if;
 end process;
end;
