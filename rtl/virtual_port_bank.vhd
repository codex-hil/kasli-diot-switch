-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
-- Eight raw Ethernet diagnostic endpoints. Every lane uses its own clock.
-- Controls/configuration and telemetry are LOCAL to that lane clock domain.
-- The caller must provide coherent CDC and synchronized reset release.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity virtual_port_bank is
 generic(DISTRIBUTED_RESETS:boolean:=false;DECODER_VALIDATED_ARMS:boolean:=false);
 port(
  clocks,resets,start,stop,arm,disarm:in std_logic_vector(7 downto 0);
  frame_count,period_cycles,run_id,bad_crc_sequence:in std_logic_vector(255 downto 0);
  frame_size:in std_logic_vector(127 downto 0);destination:in std_logic_vector(383 downto 0);
  expected_run,expected_count:in std_logic_vector(255 downto 0);
  expected_size:in std_logic_vector(127 downto 0);expected_sources:in std_logic_vector(87 downto 0);
  expected_destination:in std_logic_vector(383 downto 0);
  switch_rx_data:out std_logic_vector(63 downto 0);switch_rx_valid,switch_rx_error:out std_logic_vector(7 downto 0);
  switch_tx_data:in std_logic_vector(63 downto 0);switch_tx_valid,switch_tx_ready:in std_logic_vector(7 downto 0);
  generator_busy,analyzer_armed,analyzer_busy,analyzer_complete:out std_logic_vector(7 downto 0);
  sent,rejected:out std_logic_vector(511 downto 0);
  analyzer_counters:out std_logic_vector(6655 downto 0);
  observed_run:out std_logic_vector(255 downto 0);
  source_good:out std_logic_vector(5631 downto 0);source_last:out std_logic_vector(2815 downto 0);
  generator_resets:in std_logic_vector(7 downto 0):=(others=>'0');
  analyzer_source_resets:in std_logic_vector(87 downto 0):=(others=>'0'));
end entity;
architecture rtl of virtual_port_bank is
begin
 lanes:for p in 0 to 7 generate
  signal generator_reset:std_logic;
  signal sent_i,rejected_i:unsigned(63 downto 0);
  type counter_array is array(0 to 12) of unsigned(63 downto 0);
  signal counters:counter_array;
  signal observed:unsigned(31 downto 0);
 begin
  generator_reset<=generator_resets(p) when DISTRIBUTED_RESETS else resets(p);
  sent(64*p+63 downto 64*p)<=std_logic_vector(sent_i);
  rejected(64*p+63 downto 64*p)<=std_logic_vector(rejected_i);
  observed_run(32*p+31 downto 32*p)<=std_logic_vector(observed);
  stats:for c in 0 to 12 generate
   analyzer_counters(832*p+64*c+63 downto 832*p+64*c)<=std_logic_vector(counters(c));
  end generate;
  generator:entity work.virtual_packet_generator generic map(PORT_ID=>p)
   port map(clk=>clocks(p),reset=>generator_reset,start=>start(p),stop=>stop(p),
    frame_count=>unsigned(frame_count(32*p+31 downto 32*p)),
    period_cycles=>unsigned(period_cycles(32*p+31 downto 32*p)),
    run_id=>unsigned(run_id(32*p+31 downto 32*p)),
    bad_crc_sequence=>unsigned(bad_crc_sequence(32*p+31 downto 32*p)),
    frame_size=>unsigned(frame_size(16*p+15 downto 16*p)),destination=>destination(48*p+47 downto 48*p),
    raw_data=>switch_rx_data(8*p+7 downto 8*p),raw_dv=>switch_rx_valid(p),raw_error=>switch_rx_error(p),
    busy=>generator_busy(p),sent=>sent_i,rejected=>rejected_i);
  analyzer:entity work.virtual_packet_analyzer generic map(DISTRIBUTED_SOURCE_RESET=>DISTRIBUTED_RESETS,DECODER_VALIDATED_CONFIG=>DECODER_VALIDATED_ARMS)
   port map(clk=>clocks(p),reset=>resets(p),arm=>arm(p),disarm=>disarm(p),
    expected_run=>unsigned(expected_run(32*p+31 downto 32*p)),
    expected_count=>unsigned(expected_count(32*p+31 downto 32*p)),
    expected_size=>unsigned(expected_size(16*p+15 downto 16*p)),
    expected_sources=>expected_sources(11*p+10 downto 11*p),
    expected_destination=>expected_destination(48*p+47 downto 48*p),
    raw_data=>switch_tx_data(8*p+7 downto 8*p),raw_dv=>switch_tx_valid(p),raw_ready=>switch_tx_ready(p),
    armed=>analyzer_armed(p),busy=>analyzer_busy(p),complete=>analyzer_complete(p),observed_run=>observed,
    frames_total=>counters(0),
    frames_good=>counters(1),
    frames_bad=>counters(2),
    foreign_frames=>counters(3),
    crc_errors=>counters(4),
    length_errors=>counters(5),
    content_errors=>counters(6),
    duplicates=>counters(7),
    reordered=>counters(8),
    gap_frames=>counters(9),
    protocol_errors=>counters(10),
    stall_cycles=>counters(11),
    arm_rejected=>counters(12),
    source_good=>source_good(704*p+703 downto 704*p),source_last=>source_last(352*p+351 downto 352*p),source_resets=>analyzer_source_resets(11*p+10 downto 11*p));
 end generate;
end architecture;
