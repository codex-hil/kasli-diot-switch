-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
-- Ethernet request/reply composition. Dedicated raw TX stream; no egress arbiter.
library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
entity kd11_control_plane is
 generic(TIMEOUT_CYCLES:positive:=1000000);
 port(rx_clk,sys_clk,tx_clk,reset_p:in std_logic;
  rx_data:in std_logic_vector(7 downto 0);rx_valid,rx_error:in std_logic;
  tx_data:out std_logic_vector(7 downto 0);tx_valid:out std_logic;tx_ready:in std_logic;
  commands:out std_logic_vector(2047 downto 0);command_valid:out std_logic_vector(7 downto 0);command_ready:in std_logic_vector(7 downto 0);
  snapshot_request:out std_logic_vector(7 downto 0);snapshot_busy,snapshot_completed:in std_logic_vector(7 downto 0);
  snapshot_generation:in std_logic_vector(255 downto 0);snapshot_data:in std_logic_vector(17919 downto 0);
  rx_counters:out std_logic_vector(383 downto 0);tx_sent,tx_rejected:out unsigned(63 downto 0));
end entity;
architecture rtl of kd11_control_plane is
 signal dispatch,admit,rv,rr,tv,tr:std_logic;
 signal dl,rl:unsigned(2 downto 0);signal dt,rt,rg:unsigned(31 downto 0);
 signal dh,rh:std_logic_vector(47 downto 0);signal status:std_logic_vector(7 downto 0);signal snap:std_logic_vector(2239 downto 0);
 signal payload,received:std_logic_vector(2362 downto 0);signal release_pipe:std_logic_vector(1 downto 0):="11";
 attribute ASYNC_REG:string;attribute ASYNC_REG of release_pipe:signal is "TRUE";
begin
 bridge:entity work.kd11_control_bridge port map(rx_clk,sys_clk,reset_p,rx_data,rx_valid,rx_error,
  commands,command_valid,command_ready,dispatch,dl,dt,dh,rx_counters,admit);
 scheduler:entity work.kd11_reply_scheduler generic map(TIMEOUT_CYCLES=>TIMEOUT_CYCLES)
  port map(sys_clk,reset_p,dispatch,admit,dl,dt,dh,command_ready,snapshot_busy,snapshot_completed,snapshot_generation,snapshot_data,snapshot_request,
   rv,rr,rl,rt,rg,rh,status,snap);
 payload<=status&rh&std_logic_vector(rl)&std_logic_vector(rt)&std_logic_vector(rg)&snap;
 mailbox:entity work.virtual_command_mailbox generic map(WIDTH=>2363,RESET_HELD=>false)
  port map(sys_clk,tx_clk,reset_p,payload,rv,rr,received,tv,tr);
 process(tx_clk,reset_p) begin
  if reset_p='1' then release_pipe<="11";
  elsif rising_edge(tx_clk) then release_pipe<=release_pipe(0)&'0';end if;
 end process;
 transmitter:entity work.kd11_control_tx port map(tx_clk,release_pipe(1),tv,tr,
  received(2354 downto 2307),unsigned(received(2306 downto 2304)),unsigned(received(2303 downto 2272)),unsigned(received(2271 downto 2240)),
  received(2362 downto 2355),received(2239 downto 0),tx_data,tx_valid,tx_ready,tx_sent,tx_rejected);
end architecture;
