-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
-- One coherent reply latched per valid/ready handshake. Raw output with stalls.
library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
use work.eth_frame_common.all;
entity kd11_control_tx is
 generic(CONTROL_MAC:std_logic_vector(47 downto 0):=x"024B44313101");
 port(clk,reset:in std_logic;request_valid:in std_logic;request_ready:out std_logic;
  host_mac:in std_logic_vector(47 downto 0);lane:in unsigned(2 downto 0);transaction,generation:in unsigned(31 downto 0);
  status:in std_logic_vector(7 downto 0);snapshot:in std_logic_vector(2239 downto 0);
  raw_data:out std_logic_vector(7 downto 0);raw_valid:out std_logic;raw_ready:in std_logic;
  sent,rejected:out unsigned(63 downto 0));
end entity;
architecture rtl of kd11_control_tx is
 type state_t is (IDLE,SEND_FRAME,IFG);signal state:state_t:=IDLE;
 signal index:natural range 0 to 323:=0;signal gap:natural range 0 to 11:=0;
 signal dst:std_logic_vector(47 downto 0):=(others=>'0');signal port_id:unsigned(2 downto 0):=(others=>'0');
 signal tid,gen:unsigned(31 downto 0):=(others=>'0');signal code:std_logic_vector(7 downto 0):=(others=>'0');
 signal payload:std_logic_vector(2239 downto 0):=(others=>'0');signal crc:crc_word_t:=CRC_INIT;
 signal data:std_logic_vector(7 downto 0);signal count_sent,count_reject:unsigned(63 downto 0):=(others=>'0');
begin
 request_ready<='1' when state=IDLE and reset='0' else '0';
 raw_valid<='1' when state=SEND_FRAME else '0';raw_data<=data;sent<=count_sent;rejected<=count_reject;
 process(index,dst,port_id,tid,gen,code,payload,crc) is
 variable n:natural;variable fcs:std_logic_vector(31 downto 0);
 begin
  data<=x"00";fcs:=not flip_word(crc);
  if index<7 then data<=x"55";
  elsif index=7 then data<=x"D5";
  elsif index<320 then
   n:=index-8;
   if n<6 then data<=dst(47-8*n downto 40-8*n);
   elsif n<12 then data<=CONTROL_MAC(47-8*(n-6) downto 40-8*(n-6));
   elsif n=12 then data<=x"88";elsif n=13 then data<=x"B6";
   elsif n=14 then data<=x"4B";elsif n=15 then data<=x"44";elsif n=16 then data<=x"52";elsif n=17 then data<=x"50";
   elsif n=18 then data<=x"01";elsif n=19 then data<="00000"&std_logic_vector(port_id);
   elsif n<24 then data<=std_logic_vector(tid(31-8*(n-20) downto 24-8*(n-20)));
   elsif n=24 then data<=code;
   elsif n>=28 and n<32 then data<=std_logic_vector(gen(31-8*(n-28) downto 24-8*(n-28)));
   elsif n>=32 then data<=payload(8*(n-32)+7 downto 8*(n-32));end if;
  else data<=fcs(8*(index-320)+7 downto 8*(index-320));end if;
 end process;
 process(clk) begin if rising_edge(clk) then
  if reset='1' then state<=IDLE;index<=0;gap<=0;crc<=CRC_INIT;count_sent<=(others=>'0');count_reject<=(others=>'0');
  elsif state=IDLE then
   if request_valid='1' then
    if host_mac=x"000000000000" or host_mac(40)='1' or transaction=0 then count_reject<=count_reject+1;
    else dst<=host_mac;port_id<=lane;tid<=transaction;gen<=generation;code<=status;payload<=snapshot;
     index<=0;crc<=CRC_INIT;state<=SEND_FRAME;end if;
   end if;
  elsif state=SEND_FRAME then
   if raw_ready='1' then
    if index>=8 and index<320 then crc<=crc_next(crc,data);end if;
    if index=323 then count_sent<=count_sent+1;gap<=11;state<=IFG;else index<=index+1;end if;
   end if;
  else if gap=0 then state<=IDLE;else gap<=gap-1;end if;
  end if;
 end if;end process;
end architecture;
