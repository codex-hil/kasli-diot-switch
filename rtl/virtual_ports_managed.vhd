-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
-- SYS commands -> coherent mailbox -> lane decoder -> eight endpoints.
-- Telemetry snapshots return atomically per lane, not across all eight lanes.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity virtual_ports_managed is
 port(sys_clk,reset_p:in std_logic;lane_clocks:in std_logic_vector(7 downto 0);
  commands:in std_logic_vector(2047 downto 0);command_valid:in std_logic_vector(7 downto 0);command_ready:out std_logic_vector(7 downto 0);
  snapshot_request:in std_logic_vector(7 downto 0);snapshot_busy,snapshot_valid,snapshot_completed:out std_logic_vector(7 downto 0);
  snapshot_generation:out std_logic_vector(255 downto 0);snapshot_data:out std_logic_vector(17919 downto 0);
  switch_rx_data:out std_logic_vector(63 downto 0);switch_rx_valid,switch_rx_error:out std_logic_vector(7 downto 0);
  switch_tx_data:in std_logic_vector(63 downto 0);switch_tx_valid,switch_tx_ready:in std_logic_vector(7 downto 0));
end entity;
architecture rtl of virtual_ports_managed is
 signal generator_resets:std_logic_vector(7 downto 0);
 signal analyzer_source_resets:std_logic_vector(87 downto 0);
 signal resets,start,stop,arm,disarm,gb,aa,ab,ac:std_logic_vector(7 downto 0);
 signal counts,periods,runs,bad,observed:std_logic_vector(255 downto 0);
 signal sizes:std_logic_vector(127 downto 0);signal dst:std_logic_vector(383 downto 0);
 signal masks:std_logic_vector(87 downto 0);signal sent,rejected:std_logic_vector(511 downto 0);
 signal stats:std_logic_vector(6655 downto 0);signal sg:std_logic_vector(5631 downto 0);signal sl:std_logic_vector(2815 downto 0);
begin
 bank:entity work.virtual_port_bank generic map(DISTRIBUTED_RESETS=>true,DECODER_VALIDATED_ARMS=>true) port map(lane_clocks,resets,start,stop,arm,disarm,
  counts,periods,runs,bad,sizes,dst,runs,counts,sizes,masks,dst,
  switch_rx_data,switch_rx_valid,switch_rx_error,switch_tx_data,switch_tx_valid,switch_tx_ready,
  gb,aa,ab,ac,sent,rejected,stats,observed,sg,sl,generator_resets,analyzer_source_resets);
 lanes:for p in 0 to 7 generate
  signal local_reset:std_logic_vector(13 downto 0);signal admit:std_logic;
  signal command:std_logic_vector(255 downto 0);signal valid,ready,decoder_valid,decoder_ready,inflight:std_logic:='0';
  signal r,c,t,b:unsigned(31 downto 0);signal z:unsigned(15 downto 0);
  signal accepted_i,rejected_i:unsigned(63 downto 0);
  signal telemetry:std_logic_vector(2239 downto 0);
 begin
  -- synthesis translate_off
  arm_contract:process(lane_clocks(p)) begin if rising_edge(lane_clocks(p)) then
   if resets(p)='0' and arm(p)='1' then
    assert r/=0 and c>=1 and c<=1000000 and (z=60 or z=512 or z=1514) and
     masks(11*p+10 downto 11*p)/="00000000000" and dst(48*p+47 downto 48*p)/=x"000000000000"
     report "Managed decoder ARM configuration contract violated" severity failure;
   end if;
  end if;end process;
  -- synthesis translate_on
  distribution:entity work.kd11_reset_distribution generic map(GROUPS=>14)
   port map(lane_clocks(p),reset_p,local_reset,admit);
  resets(p)<=local_reset(0);
  analyzer_source_resets(11*p+10 downto 11*p)<=local_reset(11 downto 1);
  generator_resets(p)<=local_reset(12);
  mailbox:entity work.virtual_command_mailbox generic map(WIDTH=>256)
   port map(sys_clk,lane_clocks(p),reset_p,commands(256*p+255 downto 256*p),command_valid(p),command_ready(p),command,valid,ready);
  decoder_valid<=valid and not inflight and admit;
  ready<=inflight and decoder_ready and admit;
  process(lane_clocks(p)) begin if rising_edge(lane_clocks(p)) then
   if local_reset(13)='1' then inflight<='0';
   elsif inflight='0' then
    if valid='1' and decoder_ready='1' then inflight<='1';end if;
   elsif decoder_ready='1' then inflight<='0';end if;
  end if;end process;
  decoder:entity work.virtual_port_control port map(lane_clocks(p),local_reset(13),command,decoder_valid,decoder_ready,
   gb(p),aa(p),ab(p),start(p),stop(p),arm(p),disarm(p),r,c,t,b,z,dst(48*p+47 downto 48*p),masks(11*p+10 downto 11*p),accepted_i,rejected_i);
  runs(32*p+31 downto 32*p)<=std_logic_vector(r);counts(32*p+31 downto 32*p)<=std_logic_vector(c);
  periods(32*p+31 downto 32*p)<=std_logic_vector(t);bad(32*p+31 downto 32*p)<=std_logic_vector(b);sizes(16*p+15 downto 16*p)<=std_logic_vector(z);
  telemetry(63 downto 0)<=sent(64*p+63 downto 64*p);
  telemetry(127 downto 64)<=rejected(64*p+63 downto 64*p);
  telemetry(959 downto 128)<=stats(832*p+831 downto 832*p);
  telemetry(1663 downto 960)<=sg(704*p+703 downto 704*p);
  telemetry(2015 downto 1664)<=sl(352*p+351 downto 352*p);
  telemetry(2047 downto 2016)<=observed(32*p+31 downto 32*p);
  telemetry(2111 downto 2048)<=std_logic_vector(accepted_i);
  telemetry(2175 downto 2112)<=std_logic_vector(rejected_i);
  telemetry(2179 downto 2176)<=ac(p)&ab(p)&aa(p)&gb(p);
  telemetry(2239 downto 2180)<=(others=>'0');
  snapshot:entity work.diagnostic_snapshot generic map(WIDTH=>2240,RESET_HELD=>false)
   port map(lane_clocks(p),sys_clk,reset_p,telemetry,snapshot_request(p),snapshot_busy(p),snapshot_valid(p),snapshot_completed(p),
    snapshot_generation(32*p+31 downto 32*p),snapshot_data(2240*p+2239 downto 2240*p));
 end generate;
end architecture;
