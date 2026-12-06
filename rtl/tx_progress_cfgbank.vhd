-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
-- One coherent TX-source snapshot per port; stopped source keeps busy/invalid.
library ieee;
use ieee.std_logic_1164.all;
use work.cfgbus_common.all;
entity tx_progress_cfgbank is
 generic(PORT_INDEX:natural:=0);
 port(src_clk,reset_p:in std_logic;
      live_words:in std_logic_vector(511 downto 0);
      cfg_cmd:in cfgbus_cmd;cfg_ack:out cfgbus_ack);
end;
architecture rtl of tx_progress_cfgbank is
 signal req,busy,valid,completed:std_logic;
 signal generation:std_logic_vector(31 downto 0);
 signal data:std_logic_vector(511 downto 0);
begin
 assert PORT_INDEX<32 report "TX progress ConfigBus port index exceeds device7 space" severity failure;
 mailbox:entity work.diagnostic_snapshot generic map(WIDTH=>512)
  port map(src_clk=>src_clk,dst_clk=>cfg_cmd.clk,reset_p=>reset_p,
   src_data=>live_words,request=>req,busy=>busy,valid=>valid,
   completed=>completed,generation=>generation,data=>data);
 csr:entity work.diagnostic_cfgbus generic map(DEV_ADDR=>7,COUNT=>8,
  BASE_ADDR=>32*PORT_INDEX,WINDOW_WORDS=>32)
  port map(cfg_cmd,cfg_ack,busy,valid,generation,data,req);
end;
