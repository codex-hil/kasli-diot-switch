-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
-- Raw RX control -> one coherent 339-bit mailbox -> SYS lane demultiplexer.
-- Dispatch metadata is a SYS-domain receipt, not endpoint execution status.
library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
entity kd11_control_bridge is
 port(rx_clk,sys_clk,reset_p:in std_logic;
  raw_data:in std_logic_vector(7 downto 0);raw_dv,raw_error:in std_logic;
  commands:out std_logic_vector(2047 downto 0);command_valid:out std_logic_vector(7 downto 0);command_ready:in std_logic_vector(7 downto 0);
  dispatch_valid:out std_logic;dispatch_lane:out unsigned(2 downto 0);dispatch_transaction:out unsigned(31 downto 0);dispatch_host:out std_logic_vector(47 downto 0);
  rx_counters:out std_logic_vector(383 downto 0);dispatch_ready:in std_logic:='1');
end entity;
architecture rtl of kd11_control_bridge is
 signal release_pipe:std_logic_vector(1 downto 0):="11";
 signal rv,rr,mv,mr:std_logic;signal lane:unsigned(2 downto 0);signal tid:unsigned(31 downto 0);
 signal host:std_logic_vector(47 downto 0);signal cmd:std_logic_vector(255 downto 0);
 signal payload,delivered:std_logic_vector(338 downto 0);
 type counts_t is array(0 to 5) of unsigned(63 downto 0);signal counts:counts_t;
 attribute ASYNC_REG:string;attribute ASYNC_REG of release_pipe:signal is "TRUE";
begin
 process(rx_clk,reset_p) begin
  if reset_p='1' then release_pipe<="11";
  elsif rising_edge(rx_clk) then release_pipe<=release_pipe(0)&'0';end if;
 end process;
 receiver:entity work.kd11_control_rx port map(rx_clk,release_pipe(1),raw_data,raw_dv,raw_error,rv,rr,lane,tid,host,cmd,
  counts(0),counts(1),counts(2),counts(3),counts(4),counts(5));
 stats:for i in 0 to 5 generate rx_counters(64*i+63 downto 64*i)<=std_logic_vector(counts(i));end generate;
 payload<=host&std_logic_vector(tid)&std_logic_vector(lane)&cmd;
 mailbox:entity work.virtual_command_mailbox generic map(WIDTH=>339,DST_KEEP=>"TRUE")
  port map(rx_clk,sys_clk,reset_p,payload,rv,rr,delivered,mv,mr);
 process(delivered,mv,command_ready,reset_p,dispatch_ready) is
 variable selected:natural;
 begin
  selected:=to_integer(unsigned(delivered(258 downto 256)));
  commands<=(others=>'0');command_valid<=(others=>'0');mr<='0';dispatch_valid<='0';
  if reset_p='0' and dispatch_ready='1' then
   commands(256*selected+255 downto 256*selected)<=delivered(255 downto 0);
   command_valid(selected)<=mv;mr<=command_ready(selected);
   dispatch_valid<=mv and command_ready(selected);
  end if;
 end process;
 dispatch_lane<=unsigned(delivered(258 downto 256));dispatch_transaction<=unsigned(delivered(290 downto 259));dispatch_host<=delivered(338 downto 291);
end architecture;
