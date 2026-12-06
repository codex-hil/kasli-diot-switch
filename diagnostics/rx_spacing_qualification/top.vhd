-- Offline logical integration target; no PCS/GTP/pins/bitstream.
library ieee;use ieee.std_logic_1164.all;
entity rx_spacing_qualification_top is
 generic(RX_DIAGNOSTICS:boolean:=true);
 port(clk,rst:in std_logic;
 rx_clk,tx_clk:in std_logic_vector(2 downto 0);
 rx_enabled,tx_enabled:in std_logic_vector(2 downto 0);
 rx_data:in std_logic_vector(23 downto 0);
 rx_valid,rx_error:in std_logic_vector(2 downto 0);
 tx_data:out std_logic_vector(23 downto 0);
 tx_valid:out std_logic_vector(2 downto 0);tx_ready:in std_logic_vector(2 downto 0);
 cpu_rx_data:in std_logic_vector(7 downto 0);cpu_rx_valid,cpu_rx_last,cpu_rx_error:in std_logic;
 cpu_rx_ready:out std_logic;cpu_tx_data:out std_logic_vector(7 downto 0);
 cpu_tx_valid,cpu_tx_last:out std_logic;cpu_tx_ready:in std_logic;
 wb_cyc,wb_stb,wb_we:in std_logic;wb_adr:in std_logic_vector(17 downto 0);
 wb_dat_w:in std_logic_vector(31 downto 0);wb_sel:in std_logic_vector(3 downto 0);
 wb_dat_r:out std_logic_vector(31 downto 0);wb_ack,wb_err:out std_logic;
 tx_reset_observed:in std_logic_vector(2 downto 0):=(others=>'0');
 rx_reset_observed:in std_logic_vector(2 downto 0):=(others=>'0'));
end;
architecture rtl of rx_spacing_qualification_top is begin
 dut:entity work.switch_system generic map(P=>3,W=>8,IBUF_KBYTES=>4,
 DEFAULT_PORT_MASK=>x"00000007",EXTENDED_RX_DIAGNOSTICS=>true,FIRST_FAULT_DIAGNOSTICS=>true,
 TX_OVERFLOW_DIAGNOSTICS=>true,TX_REJECT_DIAGNOSTICS=>true,TX_PROGRESS_DIAGNOSTICS=>true,
 TRACE_PORT=>0,RX_SPACING_DIAGNOSTICS=>RX_DIAGNOSTICS)
 port map(clk=>clk,rst=>rst,rx_clk=>rx_clk,tx_clk=>tx_clk,rx_enabled=>rx_enabled,tx_enabled=>tx_enabled,rx_data=>rx_data,rx_valid=>rx_valid,rx_error=>rx_error,tx_data=>tx_data,tx_valid=>tx_valid,tx_ready=>tx_ready,cpu_rx_data=>cpu_rx_data,cpu_rx_valid=>cpu_rx_valid,cpu_rx_last=>cpu_rx_last,cpu_rx_error=>cpu_rx_error,cpu_rx_ready=>cpu_rx_ready,cpu_tx_data=>cpu_tx_data,cpu_tx_valid=>cpu_tx_valid,cpu_tx_last=>cpu_tx_last,cpu_tx_ready=>cpu_tx_ready,wb_cyc=>wb_cyc,wb_stb=>wb_stb,wb_we=>wb_we,wb_adr=>wb_adr,wb_dat_w=>wb_dat_w,wb_sel=>wb_sel,wb_dat_r=>wb_dat_r,wb_ack=>wb_ack,wb_err=>wb_err,tx_reset_observed=>tx_reset_observed,rx_reset_observed=>rx_reset_observed);
end;
