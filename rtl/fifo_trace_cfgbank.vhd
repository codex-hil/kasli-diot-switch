-- One optional trace management window, no software required for forwarding.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cfgbus_common.all;
entity fifo_trace_cfgbank is
 generic(DEV_ADDR:integer:=8;PORT_INDEX:natural:=0;TIMEOUT_CYCLES:positive:=256);
 port(src_clk,source_reset:in std_logic;
 trace_valid,trace_wrapped,trace_expired:in std_logic;
 trace_count:in natural range 0 to 64;trace_next:in natural range 0 to 63;
 memory_index:out natural range 0 to 63;memory_data:in std_logic_vector(255 downto 0);
 cfg_cmd:in cfgbus_cmd;cfg_ack:out cfgbus_ack);
end;
architecture rtl of fifo_trace_cfgbank is
 constant BASE:natural:=32*PORT_INDEX;
 signal idx:natural range 0 to 63:=0;
 signal begin_s,request,busy,done,valid,rejected,sv,sreject,full,sticky:std_logic:='0';
 signal token:std_logic_vector(63 downto 0);signal error:std_logic_vector(2 downto 0);signal response:std_logic_vector(447 downto 0);
begin
 assert PORT_INDEX<32 report "Trace ConfigBus window overflow" severity failure;
 guard:entity work.fifo_trace_session_guard port map(cfg_cmd.clk,cfg_cmd.reset_p,source_reset,begin_s,busy,sv,sreject,full,token);
 link:entity work.fifo_trace_transport generic map(TIMEOUT_CYCLES=>TIMEOUT_CYCLES)
 port map(src_clk,cfg_cmd.clk,cfg_cmd.reset_p,source_reset,sv,token,request,idx,trace_valid,trace_wrapped,trace_expired,trace_count,trace_next,memory_index,memory_data,busy,done,valid,rejected,error,response);
 process(cfg_cmd.clk)
  variable address:integer;variable word:cfgbus_word;
 begin
  if rising_edge(cfg_cmd.clk) then
   cfg_ack<=cfgbus_idle;begin_s<='0';request<='0';
   if cfg_cmd.reset_p='1' then idx<=0;sticky<='0';
   else
    if rejected='1' or sreject='1' then sticky<='1';end if;
    if cfgbus_wrcmd(cfg_cmd,DEV_ADDR) and cfg_cmd.regaddr>=BASE and cfg_cmd.regaddr<BASE+32 then
     address:=cfg_cmd.regaddr-BASE;
     if address=0 and cfg_cmd.wstrb(0)='1' then
      if cfg_cmd.wdata(2)='1' then sticky<='0';end if;
      if cfg_cmd.wdata(1 downto 0)="11" or (busy='1' and cfg_cmd.wdata(1 downto 0)/="00") then sticky<='1';
      else begin_s<=cfg_cmd.wdata(0);request<=cfg_cmd.wdata(1);end if;
     elsif address=1 and cfg_cmd.wstrb(0)='1' then
      if busy='1' or unsigned(cfg_cmd.wdata(7 downto 0))>63 then sticky<='1';else idx<=to_integer(unsigned(cfg_cmd.wdata(5 downto 0)));end if;
     else sticky<='1';end if;
    end if;
    if cfgbus_rdcmd(cfg_cmd,DEV_ADDR) and cfg_cmd.regaddr>=BASE and cfg_cmd.regaddr<BASE+32 then
     address:=cfg_cmd.regaddr-BASE;word:=(others=>'0');
     case address is
      when 0=>word(0):=busy;word(1):=valid and sv;word(2):=sv;word(3):=sticky;word(6 downto 4):=error;word(7):=full;
      when 1=>word(5 downto 0):=std_logic_vector(to_unsigned(idx,6));
      when 2=>word:=token(31 downto 0);
      when 3=>word:=token(63 downto 32);
      when 4=>word:=x"00010000";
      when 5=>word:=std_logic_vector(to_unsigned(14,32));
      when others=>if address>=8 and address<=21 and valid='1' and sv='1' then word:=response(32*(address-7)-1 downto 32*(address-8));end if;
     end case;
     if address<=5 or (address>=8 and address<=21) then cfg_ack<=cfgbus_reply(word);else cfg_ack<=cfgbus_error;end if;
    end if;
   end if;
  end if;
 end process;
end;
