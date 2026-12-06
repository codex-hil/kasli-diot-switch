-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cfgbus_common.all;
entity diagnostic_cfgbus is
 generic(DEV_ADDR:integer:=4; COUNT:positive:=4; BASE_ADDR:natural:=0; WINDOW_WORDS:positive:=1024; AVAILABLE:boolean:=true);
 port(cfg_cmd:in cfgbus_cmd;cfg_ack:out cfgbus_ack;
      busy,valid:in std_logic;
      generation:in std_logic_vector(31 downto 0);
      data:in std_logic_vector(COUNT*64-1 downto 0);
      request:out std_logic);
end;
architecture rtl of diagnostic_cfgbus is
 signal rejected:std_logic:='0';
 signal trigger:std_logic;
begin
 assert 4+2*COUNT<=WINDOW_WORDS and BASE_ADDR+WINDOW_WORDS<=1024 report "diagnostics exceed ConfigBus register space" severity failure;
 trigger<='1' when cfgbus_wrcmd(cfg_cmd,DEV_ADDR,BASE_ADDR) and
  cfg_cmd.wstrb(0)='1' and cfg_cmd.wdata(0)='1' and cfg_cmd.reset_p='0' else '0';
 request<=trigger and not busy;
 process(cfg_cmd.clk)
 variable word:cfgbus_word;
 variable addr:integer;
 begin
  if rising_edge(cfg_cmd.clk) then
   cfg_ack<=cfgbus_idle;
   if cfg_cmd.reset_p='1' then rejected<='0';
   else
    if cfgbus_wrcmd(cfg_cmd,DEV_ADDR,BASE_ADDR) and cfg_cmd.wstrb(0)='1' and cfg_cmd.wdata(2)='1' then
     rejected<='0';
    end if;
    if trigger='1' and busy='1' then rejected<='1';end if;
    if cfgbus_rdcmd(cfg_cmd,DEV_ADDR) and cfg_cmd.regaddr>=BASE_ADDR and cfg_cmd.regaddr<BASE_ADDR+WINDOW_WORDS then
     addr:=cfg_cmd.regaddr-BASE_ADDR;word:=(others=>'0');
     case addr is
      when 0=>word(0):=busy;word(1):=valid;word(2):=rejected;
      when 1=>word:=generation;
      when 2=>if AVAILABLE then word:=std_logic_vector(to_unsigned(COUNT,32));end if;
      when 3=>word:=x"00010000";
      when others=>
       if addr>=4 and addr<4+2*COUNT then
        word:=data((addr-3)*32-1 downto (addr-4)*32);
       end if;
     end case;
     if addr<4+2*COUNT then cfg_ack<=cfgbus_reply(word);
     else cfg_ack<=cfgbus_error;end if;
    end if;
   end if;
  end if;
 end process;
end;
