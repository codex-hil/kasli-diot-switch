-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
use work.switch_types.all;
entity cpu_port is
 port(clk,rst:in std_logic;
      rx_data:in std_logic_vector(7 downto 0);rx_valid,rx_last,rx_error:in std_logic;
      rx_ready:out std_logic;tx_data:out std_logic_vector(7 downto 0);
      tx_valid,tx_last:out std_logic;tx_ready:in std_logic;
      prx:out port_rx_m2s;ptx:in port_tx_s2m;pctrl:out port_tx_m2s);
end;
architecture rtl of cpu_port is begin
 -- Host streams omit preamble and FCS. Existing adapter pads and appends FCS
 -- on ingress, and strips FCS on egress. Host stalls cannot block other egresses.
 u:entity work.port_stream
 generic map(RX_HAS_FCS=>false,TX_HAS_FCS=>false,RX_MIN_FRM=>64,DELAY_REG=>true)
 port map(rx_clk=>clk,rx_data=>rx_data,rx_error=>rx_error,rx_last=>rx_last,
 rx_valid=>rx_valid,rx_ready=>rx_ready,rx_reset=>rst,
 tx_clk=>clk,tx_data=>tx_data,tx_last=>tx_last,tx_valid=>tx_valid,
 tx_ready=>tx_ready,tx_reset=>rst,prx_data=>prx,ptx_data=>ptx,ptx_ctrl=>pctrl);
end;
