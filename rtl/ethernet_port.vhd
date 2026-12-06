-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
-- Adapter around existing SatCat5 preamble logic; no duplicate CRC engine.
library ieee;
use ieee.std_logic_1164.all;
use work.switch_types.all;
use work.ptp_types.all;
use work.common_primitives.all;
entity ethernet_port is
 generic(TX_PROGRESS_DIAGNOSTICS:boolean:=false;RX_SPACING_DIAGNOSTICS:boolean:=false);
 port (tx_clk, rx_clk, reset_p, rx_enabled, tx_enabled : in std_logic;
       rx_data : in std_logic_vector(7 downto 0);
       rx_valid, rx_error : in std_logic;
       tx_data : out std_logic_vector(7 downto 0);
       tx_valid : out std_logic;
       tx_ready : in std_logic;
       rx_frame_abort : out std_logic;
       prx : out port_rx_m2s;
       ptx : in port_tx_s2m;
       pctrl : out port_tx_m2s;
       tx_link_observed : in std_logic := '1';
       tx_progress_words : out std_logic_vector(511 downto 0) := (others=>'0');
       tx_reset_observed : in std_logic := '0';
       rx_spacing_words : out std_logic_vector(767 downto 0) := (others=>'0');
       rx_reset_observed : in std_logic := '0');
end;
architecture rtl of ethernet_port is
 signal dv, ce, power_on,rx_lock : std_logic;
 signal rx_reset,tx_reset : std_logic;
 signal spacing_invalidate:std_logic;
 signal frame_error,was_valid : std_logic := '0';
begin
 rx_reset_sync:sync_reset port map(in_reset_p=>reset_p,out_reset_p=>rx_reset,out_clk=>rx_clk);
 tx_reset_sync:sync_reset port map(in_reset_p=>reset_p,out_reset_p=>tx_reset,out_clk=>tx_clk);
 -- Frame-scoped error, including preamble/SFD and the first idle/termination
 -- cycle. Keep it through the preamble receiver's final-byte pipeline, and
 -- clear only on the next raw frame or port reset. Idle errors do not poison
 -- a later frame. This is an RX-domain integrity sideband, not a CDC signal.
 rx_frame_abort <= frame_error;
 process(rx_clk,rx_reset) begin
  if rx_reset='1' then frame_error<='0';was_valid<='0';
  elsif rising_edge(rx_clk) then
   if rx_enabled='0' then frame_error<='0';was_valid<='0';
   else
    if rx_valid='1' and was_valid='0' then frame_error<=rx_error;
    elsif rx_valid='1' or was_valid='1' then frame_error<=frame_error or rx_error;
    end if;
    was_valid<=rx_valid;
   end if;
  end if;
 end process;
 -- History reset reuses the existing asynchronous-assert/synchronous-release
 -- TX global reset. Observed PCS reset must be a separate TX-synchronous tap;
 -- it never resets history or controls the datapath.
 -- A separate raw link tap avoids conflating administrator disable with
 -- physical link loss. Caller must connect it when diagnostics are enabled.
 progress:if TX_PROGRESS_DIAGNOSTICS generate
  monitor:entity work.tx_progress_monitor
   port map(clk=>tx_clk,monitor_reset=>tx_reset,port_reset=>tx_reset_observed,
    link_up=>tx_link_observed,tx_valid=>dv,tx_ready=>tx_ready,words=>tx_progress_words);
 end generate;
 no_progress:if not TX_PROGRESS_DIAGNOSTICS generate
  tx_progress_words<=(others=>'0');
 end generate;
 spacing_invalidate<=rx_reset_observed or not rx_enabled;
 spacing_on:if RX_SPACING_DIAGNOSTICS generate
  monitor:entity work.rx_spacing_monitor
   port map(clk=>rx_clk,reset_p=>reset_p,invalidate_p=>spacing_invalidate,
    rx_valid=>rx_valid,rx_error=>rx_error,words=>rx_spacing_words);
 end generate;
 spacing_off:if not RX_SPACING_DIAGNOSTICS generate rx_spacing_words<=(others=>'0');end generate;
 power_on <= not tx_reset and tx_enabled;
 rx_lock <= rx_enabled and not rx_reset;
 tx_valid <= dv;
 -- Let idle/IFG progress even when PCS deasserts READY while idle.
 -- Once VALID is asserted, retain each preamble/payload byte until accepted.
 ce <= tx_ready or not dv;
 rx : entity work.eth_preamble_rx
 generic map(DV_XOR_ERR=>false)
 port map(raw_clk=>rx_clk,raw_lock=>rx_lock,raw_data=>rx_data,
          raw_dv=>rx_valid,raw_err=>rx_error,rate_word=>get_rate_word(1000),
          status=>(others=>'0'),rx_data=>prx);
 tx : entity work.eth_preamble_tx
 generic map(DV_XOR_ERR=>false)
 port map(out_data=>tx_data,out_dv=>dv,out_err=>open,tx_clk=>tx_clk,
          tx_pwren=>power_on,tx_pkten=>tx_enabled,tx_cken=>ce,
          tx_idle=>"1111",tx_data=>ptx,tx_ctrl=>pctrl);
end;
