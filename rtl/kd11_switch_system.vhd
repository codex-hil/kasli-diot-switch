-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
-- Diagnostic composition: virtual lanes0..7, physical raw SFP ports8..10.
-- No pin/PCS/clock generation here. CPU structural port11 remains disabled.
library ieee;
use ieee.std_logic_1164.all;
entity kd11_switch_system is
 port(sys_clk,reset_p:in std_logic;lane_clocks:in std_logic_vector(7 downto 0);
  sfp_rx_clocks,sfp_tx_clocks,sfp_rx_enabled,sfp_tx_enabled:in std_logic_vector(2 downto 0);
  sfp_rx_data:in std_logic_vector(23 downto 0);sfp_rx_valid,sfp_rx_error:in std_logic_vector(2 downto 0);
  sfp_tx_data:out std_logic_vector(23 downto 0);sfp_tx_valid:out std_logic_vector(2 downto 0);sfp_tx_ready:in std_logic_vector(2 downto 0);
  commands:in std_logic_vector(2047 downto 0);command_valid:in std_logic_vector(7 downto 0);command_ready:out std_logic_vector(7 downto 0);
  snapshot_request:in std_logic_vector(7 downto 0);snapshot_busy,snapshot_valid,snapshot_completed:out std_logic_vector(7 downto 0);
  snapshot_generation:out std_logic_vector(255 downto 0);snapshot_data:out std_logic_vector(17919 downto 0);
  wb_cyc,wb_stb,wb_we:in std_logic;wb_adr:in std_logic_vector(17 downto 0);wb_dat_w:in std_logic_vector(31 downto 0);
  wb_sel:in std_logic_vector(3 downto 0);wb_dat_r:out std_logic_vector(31 downto 0);wb_ack,wb_err:out std_logic);
end entity;
architecture rtl of kd11_switch_system is
 signal rxcl,txcl,rxen,txen,rv,re,tv,tr:std_logic_vector(10 downto 0);
 signal rd,td:std_logic_vector(87 downto 0);
begin
 rxcl<=sfp_rx_clocks&lane_clocks;txcl<=sfp_tx_clocks&lane_clocks;
 rxen<=sfp_rx_enabled&x"FF";txen<=sfp_tx_enabled&x"FF";
 rd(87 downto 64)<=sfp_rx_data;rv(10 downto 8)<=sfp_rx_valid;re(10 downto 8)<=sfp_rx_error;
 sfp_tx_data<=td(87 downto 64);sfp_tx_valid<=tv(10 downto 8);tr<=sfp_tx_ready&x"FF";
 endpoints:entity work.virtual_ports_managed port map(sys_clk,reset_p,lane_clocks,commands,command_valid,command_ready,
  snapshot_request,snapshot_busy,snapshot_valid,snapshot_completed,snapshot_generation,snapshot_data,
  rd(63 downto 0),rv(7 downto 0),re(7 downto 0),td(63 downto 0),tv(7 downto 0),tr(7 downto 0));
 fabric:entity work.switch_system generic map(P=>11,W=>16,IBUF_KBYTES=>4,DEFAULT_PORT_MASK=>x"000007FF",LOCAL_ADMIN_RESET=>true,SHARED_ADMIN_PORTS=>8)
  port map(clk=>sys_clk,rst=>reset_p,rx_clk=>rxcl,tx_clk=>txcl,rx_enabled=>rxen,tx_enabled=>txen,
   rx_data=>rd,rx_valid=>rv,rx_error=>re,tx_data=>td,tx_valid=>tv,tx_ready=>tr,
   cpu_rx_data=>x"00",cpu_rx_valid=>'0',cpu_rx_last=>'0',cpu_rx_error=>'0',cpu_rx_ready=>open,
   cpu_tx_data=>open,cpu_tx_valid=>open,cpu_tx_last=>open,cpu_tx_ready=>'1',
   wb_cyc=>wb_cyc,wb_stb=>wb_stb,wb_we=>wb_we,wb_adr=>wb_adr,wb_dat_w=>wb_dat_w,wb_sel=>wb_sel,
   wb_dat_r=>wb_dat_r,wb_ack=>wb_ack,wb_err=>wb_err);
end architecture;
