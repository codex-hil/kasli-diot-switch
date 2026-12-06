-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
-- Finite raw Ethernet injector before eth_preamble_rx; no RX backpressure.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.eth_frame_common.all;
use work.virtual_traffic_pkg.all;
entity virtual_packet_generator is
 generic(PORT_ID:natural range 0 to 10:=0;MAX_RUN_CYCLES:positive:=2000000000);
 port(clk,reset,start,stop:in std_logic;
  frame_count,period_cycles,run_id,bad_crc_sequence:in unsigned(31 downto 0);
  frame_size:in unsigned(15 downto 0);destination:in std_logic_vector(47 downto 0);
  raw_data:out std_logic_vector(7 downto 0);raw_dv,raw_error,busy:out std_logic;
  sent,rejected:out unsigned(63 downto 0));
end entity;
architecture rtl of virtual_packet_generator is
 type state_t is (IDLE,ADMIT_SUM,ADMIT_TOTAL,ADMIT_CHECK,SEND_FRAME,WAIT_PERIOD);
 signal state:state_t:=IDLE;
 signal size:natural range 60 to 1514:=60;
 signal index:natural range 0 to 1525:=0;
 signal run,seq,bad,remaining,period,countdown:unsigned(31 downto 0):=(others=>'0');
 signal dst:std_logic_vector(47 downto 0):=(others=>'0');
 signal crc:crc_word_t:=CRC_INIT;
 signal data:std_logic_vector(7 downto 0);
 signal sent_i:unsigned(63 downto 0):=(others=>'0');
 signal rejected_low:unsigned(15 downto 0):=(others=>'0');
 signal rejected_high:unsigned(47 downto 0):=(others=>'0');
 signal start_last,stopping:std_logic:='0';
 signal p0,p1,p2,p3:unsigned(31 downto 0):=(others=>'0');
 signal sum0,sum1,total:unsigned(63 downto 0):=(others=>'0');
begin
 sent<=sent_i;rejected<=rejected_high & rejected_low;raw_error<='0';
 raw_dv<='1' when state=SEND_FRAME else '0';busy<='0' when state=IDLE else '1';raw_data<=data;
 process(index,run,seq,dst,size,crc,bad) is
 variable fcs:std_logic_vector(31 downto 0);
 variable b:std_logic_vector(7 downto 0);
 begin
  fcs:=not flip_word(crc);b:=x"00";
  if index<7 then b:=x"55";
  elsif index=7 then b:=x"D5";
  elsif index<size+8 then b:=virtual_byte(PORT_ID,run,seq,dst,size,index-8);
  elsif index<size+12 then
   b:=fcs((index-size-8)*8+7 downto (index-size-8)*8);
   if seq=bad and index=size+8 then b:=b xor x"01";end if;
  end if;
  data<=b;
 end process;
 process(clk) is
 variable valid_config:boolean;
 variable rejects:natural range 0 to 2;
 begin if rising_edge(clk) then
  if reset='1' then state<=IDLE;index<=0;sent_i<=(others=>'0');rejected_low<=(others=>'0');rejected_high<=(others=>'0');start_last<='0';stopping<='0';
  else
   rejects:=0;start_last<=start;
   if stop='1' and state/=IDLE then stopping<='1';end if;
   if start='1' and start_last='0' then
    valid_config:=state=IDLE and stop='0' and frame_count>=1 and frame_count<=1000000 and run_id/=0 and
      (frame_size=60 or frame_size=512 or frame_size=1514) and period_cycles>=resize(frame_size,32)+24 and
      destination/=x"000000000000" and bad_crc_sequence<=frame_count;
    if valid_config then
     size<=to_integer(frame_size);remaining<=frame_count;period<=period_cycles;
     run<=run_id;seq<=to_unsigned(1,32);bad<=bad_crc_sequence;dst<=destination;index<=0;crc<=CRC_INIT;
     sent_i<=(others=>'0');stopping<='0';
     p0<=frame_count(15 downto 0)*period_cycles(15 downto 0);
     p1<=frame_count(15 downto 0)*period_cycles(31 downto 16);
     p2<=frame_count(31 downto 16)*period_cycles(15 downto 0);
     p3<=frame_count(31 downto 16)*period_cycles(31 downto 16);state<=ADMIT_SUM;
    else rejects:=rejects+1;end if;
   end if;
   if state=ADMIT_SUM then
    sum0<=resize(p0,64)+shift_left(resize(p1,64),16);
    sum1<=shift_left(resize(p2,64),16)+shift_left(resize(p3,64),32);state<=ADMIT_TOTAL;
   elsif state=ADMIT_TOTAL then total<=sum0+sum1;state<=ADMIT_CHECK;
   elsif state=ADMIT_CHECK then
    if total>to_unsigned(MAX_RUN_CYCLES,64) then rejects:=rejects+1;state<=IDLE;
    elsif stop='1' or stopping='1' then state<=IDLE;
    else countdown<=period-1;state<=SEND_FRAME;end if;
   elsif state=SEND_FRAME then
    if countdown/=0 then countdown<=countdown-1;end if;
    if index>=8 and index<size+8 then crc<=crc_next(crc,data);end if;
    if index=size+11 then
     sent_i<=sent_i+1;remaining<=remaining-1;state<=WAIT_PERIOD;index<=0;
    else index<=index+1;end if;
   elsif state=WAIT_PERIOD then
    if countdown/=0 then countdown<=countdown-1;
    elsif remaining=0 or stopping='1' or stop='1' then state<=IDLE;
    else seq<=seq+1;crc<=CRC_INIT;index<=0;countdown<=period-1;state<=SEND_FRAME;end if;
   end if;
   if rejects/=0 then
    rejected_low<=rejected_low+to_unsigned(rejects,16);
    if (rejects=1 and rejected_low=to_unsigned(65535,16)) or
       (rejects=2 and rejected_low>=to_unsigned(65534,16)) then
     rejected_high<=rejected_high+1;
    end if;
   end if;
  end if;
 end if;end process;
end architecture;
