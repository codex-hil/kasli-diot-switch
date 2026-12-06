-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
-- Optional DEV9 coherent RX telemetry. Timeout/cancel reset ONLY this mailbox.
-- Published data is hidden on request, timeout and cancel; monitor history and
-- the forwarding path have no reset/control dependency on this module.
library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
use work.cfgbus_common.all;
entity rx_spacing_cfgbank is
 generic(PORT_INDEX:natural:=0;TIMEOUT_CYCLES:positive:=256;RESET_HOLD_CYCLES:positive:=4);
 port(src_clk,reset_p:in std_logic;live_words:in std_logic_vector(767 downto 0);
      cfg_cmd:in cfgbus_cmd;cfg_ack:out cfgbus_ack);
end;
architecture rtl of rx_spacing_cfgbank is
 constant BASE:natural:=32*PORT_INDEX;
 type state_t is (RESET_ASSERT,RESET_RELEASE,IDLE,WAIT_REPLY);
 signal state:state_t:=RESET_ASSERT;
 signal timer:natural range 0 to TIMEOUT_CYCLES-1:=0;
 signal hold_count:natural range 0 to RESET_HOLD_CYCLES-1:=0;
 signal req,mb_busy,mb_valid,mb_done,mb_reset:std_logic:='0';
 signal local_reset:std_logic:='1';
 signal mb_generation:std_logic_vector(31 downto 0);
 signal mb_data,published:std_logic_vector(767 downto 0):=(others=>'0');
 signal generation:unsigned(31 downto 0):=(others=>'0');
 signal fresh,rejected,timed_out,cancelled:std_logic:='0';
begin
 assert PORT_INDEX<32 and TIMEOUT_CYCLES>=16 report "RX spacing CSR index/timeout outside supported range" severity failure;
 -- Registered local reset avoids a combinational FSM decode on async reset pins.
 mb_reset<=reset_p or cfg_cmd.reset_p or local_reset;
 mailbox:entity work.diagnostic_snapshot generic map(WIDTH=>768)
 port map(src_clk,cfg_cmd.clk,mb_reset,live_words,req,mb_busy,mb_valid,mb_done,mb_generation,mb_data);
 process(cfg_cmd.clk,reset_p)
  variable address:integer;variable word:cfgbus_word;
 begin
  if reset_p='1' then
   cfg_ack<=cfgbus_idle;local_reset<='1';state<=RESET_ASSERT;timer<=0;hold_count<=0;req<='0';
   published<=(others=>'0');generation<=(others=>'0');fresh<='0';rejected<='0';timed_out<='0';cancelled<='0';
  elsif rising_edge(cfg_cmd.clk) then
   cfg_ack<=cfgbus_idle;req<='0';
   if cfg_cmd.reset_p='1' then
    local_reset<='1';state<=RESET_ASSERT;timer<=0;hold_count<=0;published<=(others=>'0');generation<=(others=>'0');fresh<='0';rejected<='0';timed_out<='0';cancelled<='0';
   else
    case state is
     when RESET_ASSERT =>
      if hold_count=RESET_HOLD_CYCLES-1 then local_reset<='0';hold_count<=0;state<=RESET_RELEASE;else hold_count<=hold_count+1;end if;
     when RESET_RELEASE =>
      if hold_count=RESET_HOLD_CYCLES-1 then
       if mb_busy='0' then state<=IDLE;hold_count<=0;end if;
      else hold_count<=hold_count+1;end if;
     when IDLE => null;
     when WAIT_REPLY =>
      if mb_done='1' and mb_valid='1' then
       published<=mb_data;generation<=generation+1;fresh<='1';state<=IDLE;
      elsif timer=TIMEOUT_CYCLES-1 then
       published<=(others=>'0');fresh<='0';timed_out<='1';local_reset<='1';state<=RESET_ASSERT;hold_count<=0;timer<=0;
      else timer<=timer+1;end if;
    end case;
    if cfgbus_wrcmd(cfg_cmd,9) and cfg_cmd.regaddr>=BASE and cfg_cmd.regaddr<BASE+32 then
     address:=cfg_cmd.regaddr-BASE;
     if address=0 and cfg_cmd.wstrb(0)='1' then
      if cfg_cmd.wdata(2)='1' then rejected<='0';timed_out<='0';cancelled<='0';end if;
      if cfg_cmd.wdata(31 downto 3)/=(31 downto 3=>'0') or cfg_cmd.wdata(1 downto 0)="11" then rejected<='1';
      elsif cfg_cmd.wdata(1)='1' then
       local_reset<='1';state<=RESET_ASSERT;hold_count<=0;timer<=0;fresh<='0';published<=(others=>'0');cancelled<='1';generation<=generation;
      elsif cfg_cmd.wdata(0)='1' then
       if state=IDLE and mb_busy='0' then req<='1';timer<=0;state<=WAIT_REPLY;fresh<='0';published<=(others=>'0');
       else rejected<='1';end if;
      end if;
     elsif address/=0 then rejected<='1';end if;
    end if;
    if cfgbus_rdcmd(cfg_cmd,9) and cfg_cmd.regaddr>=BASE and cfg_cmd.regaddr<BASE+32 then
     address:=cfg_cmd.regaddr-BASE;word:=(others=>'0');
     case address is
      when 0=>if state/=IDLE then word(0):='1';end if;word(1):=fresh;word(2):=rejected;word(3):=timed_out;word(4):=cancelled;
      when 1=>word:=std_logic_vector(generation);
      when 2=>word:=std_logic_vector(to_unsigned(12,32));
      when 3=>word:=x"00010000";
      when others=>if address>=4 and address<28 and fresh='1' then word:=published(32*(address-3)-1 downto 32*(address-4));end if;
     end case;
     if address<28 then cfg_ack<=cfgbus_reply(word);else cfg_ack<=cfgbus_error;end if;
    end if;
   end if;
  end if;
 end process;
end;
