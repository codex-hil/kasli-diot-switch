-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cfgbus_common.all;
entity register_interface is
 port(clk,rst:in std_logic;wb_cyc,wb_stb,wb_we:in std_logic;
 wb_adr:in std_logic_vector(17 downto 0); -- WORD address: dev[17:10],reg[9:0]
 wb_dat_w:in std_logic_vector(31 downto 0);wb_sel:in std_logic_vector(3 downto 0);
 wb_dat_r:out std_logic_vector(31 downto 0);wb_ack,wb_err:out std_logic;
 cmd:out cfgbus_cmd;reply:in cfgbus_ack);
end;
architecture rtl of register_interface is
 type state_t is (IDLE,WAIT_READ,RESPOND,TURNAROUND);
 signal state:state_t:=IDLE;
 signal timer:integer range 0 to 31:=0;
 signal ci:cfgbus_cmd:=CFGBUS_CMD_NULL;
 signal ack_i,err_i:std_logic:='0';
begin
 cmd<=ci;ci.clk<=clk;ci.reset_p<=rst;
 wb_ack<=ack_i and wb_cyc;wb_err<=err_i and wb_cyc;
 process(clk) begin if rising_edge(clk) then
  ci.wrcmd<='0';ci.rdcmd<='0';ack_i<='0';err_i<='0';
  if rst='1' then state<=IDLE;wb_dat_r<=(others=>'0');timer<=0;
  else case state is
  when IDLE=>
   if wb_cyc='1' and wb_stb='1' then
    ci.devaddr<=to_integer(unsigned(wb_adr(17 downto 10)));
    ci.regaddr<=to_integer(unsigned(wb_adr(9 downto 0)));
    ci.wdata<=wb_dat_w;ci.wstrb<=wb_sel;ci.sysaddr<=0;
    ci.wrcmd<=wb_we;ci.rdcmd<=not wb_we;timer<=0;
    if wb_we='1' then state<=RESPOND;else state<=WAIT_READ;end if;
   end if;
  when WAIT_READ=>
   if wb_cyc='0' then state<=IDLE;
   elsif reply.rdack='1' then wb_dat_r<=reply.rdata;state<=RESPOND;
   elsif reply.rderr='1' or timer=31 then err_i<='1';state<=TURNAROUND;
   else timer<=timer+1;end if;
  when RESPOND=>ack_i<='1';state<=TURNAROUND;
  when TURNAROUND=>state<=IDLE;
  end case;end if;
 end if;end process;
end;
