-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
-- Raw 3-SFP diagnostic top. SFP0 carries management; no PCS/pin/clock generation.
library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
entity kd11_diagnostic_system is
 port(sys_clk,reset_p:in std_logic;lane_clocks:in std_logic_vector(7 downto 0);
  sfp_rx_clocks,sfp_tx_clocks,sfp_rx_enabled,sfp_tx_enabled:in std_logic_vector(2 downto 0);
  sfp_rx_data:in std_logic_vector(23 downto 0);sfp_rx_valid,sfp_rx_error:in std_logic_vector(2 downto 0);
  sfp_tx_data:out std_logic_vector(23 downto 0);sfp_tx_valid:out std_logic_vector(2 downto 0);sfp_tx_ready:in std_logic_vector(2 downto 0);
  wb_cyc,wb_stb,wb_we:in std_logic;wb_adr:in std_logic_vector(17 downto 0);wb_dat_w:in std_logic_vector(31 downto 0);
  wb_sel:in std_logic_vector(3 downto 0);wb_dat_r:out std_logic_vector(31 downto 0);wb_ack,wb_err:out std_logic);
end entity;
architecture rtl of kd11_diagnostic_system is
 signal commands:std_logic_vector(2047 downto 0);signal cv,cr,sr,sb,sv,sc:std_logic_vector(7 downto 0);
 signal gen:std_logic_vector(255 downto 0);signal snapshots:std_logic_vector(17919 downto 0);
 signal filtered:std_logic_vector(23 downto 0);signal fv,fe,tv,tr:std_logic_vector(2 downto 0);signal td:std_logic_vector(23 downto 0);
 signal reply_data:std_logic_vector(7 downto 0);signal reply_valid,reply_ready:std_logic;
 signal rx_release,tx_release:std_logic_vector(1 downto 0):="11";
 attribute ASYNC_REG:string;attribute ASYNC_REG of rx_release,tx_release:signal is "TRUE";
begin
 process(sfp_rx_clocks(0),reset_p) begin
  if reset_p='1' then rx_release<="11";elsif rising_edge(sfp_rx_clocks(0)) then rx_release<=rx_release(0)&'0';end if;
 end process;
 process(sfp_tx_clocks(0),reset_p) begin
  if reset_p='1' then tx_release<="11";elsif rising_edge(sfp_tx_clocks(0)) then tx_release<=tx_release(0)&'0';end if;
 end process;
 filter:entity work.kd11_control_filter port map(sfp_rx_clocks(0),rx_release(1),sfp_rx_data(7 downto 0),sfp_rx_valid(0),sfp_rx_error(0),filtered(7 downto 0),fv(0),fe(0),open,open);
 filtered(23 downto 8)<=sfp_rx_data(23 downto 8);fv(2 downto 1)<=sfp_rx_valid(2 downto 1);fe(2 downto 1)<=sfp_rx_error(2 downto 1);
 control:entity work.kd11_control_plane port map(sfp_rx_clocks(0),sys_clk,sfp_tx_clocks(0),reset_p,
  sfp_rx_data(7 downto 0),sfp_rx_valid(0),sfp_rx_error(0),reply_data,reply_valid,reply_ready,
  commands,cv,cr,sr,sb,sc,gen,snapshots,open,open,open);
 fabric:entity work.kd11_switch_system port map(sys_clk,reset_p,lane_clocks,sfp_rx_clocks,sfp_tx_clocks,sfp_rx_enabled,sfp_tx_enabled,
  filtered,fv,fe,td,tv,tr,commands,cv,cr,sr,sb,sv,sc,gen,snapshots,wb_cyc,wb_stb,wb_we,wb_adr,wb_dat_w,wb_sel,wb_dat_r,wb_ack,wb_err);
 arbiter:entity work.kd11_frame_arbiter port map(sfp_tx_clocks(0),tx_release(1),reply_data,td(7 downto 0),reply_valid,tv(0),reply_ready,tr(0),sfp_tx_data(7 downto 0),sfp_tx_valid(0),sfp_tx_ready(0));
 sfp_tx_data(23 downto 8)<=td(23 downto 8);sfp_tx_valid(2 downto 1)<=tv(2 downto 1);tr(2 downto 1)<=sfp_tx_ready(2 downto 1);
end architecture;
