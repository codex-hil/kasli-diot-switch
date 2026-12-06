-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
-- Complete-frame laboratory checker. Counters commit only after dv falls.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.eth_frame_common.all;
use work.virtual_traffic_pkg.all;
entity virtual_packet_analyzer is
 generic(DISTRIBUTED_SOURCE_RESET:boolean:=false;DECODER_VALIDATED_CONFIG:boolean:=false);
 port(clk,reset,arm,disarm:in std_logic;
  expected_run,expected_count:in unsigned(31 downto 0);expected_size:in unsigned(15 downto 0);
  expected_sources:in std_logic_vector(10 downto 0);expected_destination:in std_logic_vector(47 downto 0);
  raw_data:in std_logic_vector(7 downto 0);raw_dv,raw_ready:in std_logic;
  armed,busy,complete:out std_logic;observed_run:out unsigned(31 downto 0);
  frames_total,frames_good,frames_bad,foreign_frames,crc_errors,length_errors,content_errors,
  duplicates,reordered,gap_frames,protocol_errors,stall_cycles,arm_rejected:out unsigned(63 downto 0);
  source_good:out std_logic_vector(703 downto 0);source_last:out std_logic_vector(351 downto 0);
  source_resets:in std_logic_vector(10 downto 0):=(others=>'0'));
end entity;
architecture rtl of virtual_packet_analyzer is
 type header_t is array(0 to 29) of std_logic_vector(7 downto 0);
 type counts_t is array(0 to 10) of unsigned(63 downto 0);
 type seqs_t is array(0 to 10) of unsigned(31 downto 0);
 signal source_clear,source_advance,config_valid:std_logic;
 signal source_sequence:unsigned(31 downto 0);
 signal header:header_t:=(others=>(others=>'0'));
 signal good:counts_t:=(others=>(others=>'0'));signal last:seqs_t:=(others=>(others=>'0'));
 signal armed_i,in_frame,configured,arm_last,pending_disarm,content_bad,stalled:std_logic:='0';
 signal stalled_data:std_logic_vector(7 downto 0):=(others=>'0');
 signal index:natural range 0 to 2047:=0;
 signal crc:crc_word_t:=CRC_INIT;
 signal frame_header_bad:std_logic:='1';
 signal frame_duplicate,frame_reordered:std_logic:='0';
 signal frame_source:std_logic_vector(10 downto 0):=(others=>'0');
 signal frame_gap:unsigned(31 downto 0):=(others=>'0');
 signal run,count:unsigned(31 downto 0):=(others=>'0');signal size:natural range 60 to 1514:=60;
 signal mask:std_logic_vector(10 downto 0):=(others=>'0');signal dst:std_logic_vector(47 downto 0):=(others=>'0');
 signal total_i,good_i,bad_i,foreign_i,crc_i,length_i,content_i,duplicate_i,reorder_i,gap_i,protocol_i,stall_i,reject_i:unsigned(63 downto 0):=(others=>'0');
begin
 -- Only the managed bank wired exclusively to virtual_port_control may enable this.
 config_valid<='1' when DECODER_VALIDATED_CONFIG or (expected_run/=0 and expected_count>=1 and expected_count<=1000000 and
     (expected_size=60 or expected_size=512 or expected_size=1514) and expected_sources/="00000000000" and expected_destination/=x"000000000000") else '0';
 source_sequence<=unsigned(std_logic_vector'(header(24)&header(25)&header(26)&header(27)));
 source_clear<='1' when reset='0' and arm='1' and arm_last='0' and armed_i='0' and raw_dv='0' and in_frame='0' and config_valid='1' else '0';
 source_advance<='1' when reset='0' and armed_i='1' and in_frame='1' and raw_dv='0' and
  frame_header_bad='0' and content_bad='0' and stalled='0' and index=size+12 and crc=CRC_RESIDUE and
  frame_duplicate='0' and frame_reordered='0' else '0';
 source_storage:for p in 0 to 10 generate
  signal local_reset:std_logic;
 begin
  local_reset<=source_resets(p) when DISTRIBUTED_SOURCE_RESET else reset;
  process(clk) begin if rising_edge(clk) then
   if local_reset='1' or source_clear='1' then good(p)<=(others=>'0');last(p)<=(others=>'0');
   elsif source_advance='1' and frame_source(p)='1' then good(p)<=good(p)+1;last(p)<=source_sequence;end if;
  end if;end process;
 end generate;
 armed<=armed_i;busy<=in_frame;observed_run<=run;
 frames_total<=total_i;frames_good<=good_i;frames_bad<=bad_i;foreign_frames<=foreign_i;
 crc_errors<=crc_i;length_errors<=length_i;content_errors<=content_i;duplicates<=duplicate_i;
 reordered<=reorder_i;gap_frames<=gap_i;protocol_errors<=protocol_i;stall_cycles<=stall_i;arm_rejected<=reject_i;
 outputs:for p in 0 to 10 generate
  source_good(64*p+63 downto 64*p)<=std_logic_vector(good(p));
  source_last(32*p+31 downto 32*p)<=std_logic_vector(last(p));
 end generate;
 process(armed_i,in_frame,configured,bad_i,foreign_i,protocol_i,good,last,mask,count) is
 variable ok:boolean;
 begin
  ok:=configured='1' and armed_i='0' and in_frame='0' and bad_i=0 and foreign_i=0 and protocol_i=0;
  for p in 0 to 10 loop
   if mask(p)='1' then ok:=ok and good(p)=resize(count,64) and last(p)=count;end if;
  end loop;
  if ok then complete<='1';else complete<='0';end if;
 end process;
 process(clk) is
 variable idx:natural;variable src:natural range 0 to 10;
 variable run_rx,seq_rx:unsigned(31 downto 0);
 variable word:std_logic_vector(31 downto 0);
 variable proto,header_bad,bad_frame,diagnostic:boolean;
 begin if rising_edge(clk) then
  if reset='1' then
   frame_duplicate<='0';frame_reordered<='0';frame_header_bad<='1';frame_source<=(others=>'0');frame_gap<=(others=>'0');armed_i<='0';in_frame<='0';configured<='0';arm_last<='0';pending_disarm<='0';stalled<='0';index<=0;content_bad<='0';crc<=CRC_INIT;
   run<=(others=>'0');count<=(others=>'0');mask<=(others=>'0');dst<=(others=>'0');size<=60;
   total_i<=(others=>'0');good_i<=(others=>'0');bad_i<=(others=>'0');foreign_i<=(others=>'0');
   crc_i<=(others=>'0');length_i<=(others=>'0');content_i<=(others=>'0');duplicate_i<=(others=>'0');reorder_i<=(others=>'0');gap_i<=(others=>'0');protocol_i<=(others=>'0');stall_i<=(others=>'0');reject_i<=(others=>'0');
  else
   arm_last<=arm;
   if arm='1' and arm_last='0' then
    if armed_i='0' and raw_dv='0' and in_frame='0' and config_valid='1' then
     run<=expected_run;count<=expected_count;size<=to_integer(expected_size);mask<=expected_sources;dst<=expected_destination;
     armed_i<='1';configured<='1';pending_disarm<='0';stalled<='0';
     total_i<=(others=>'0');good_i<=(others=>'0');bad_i<=(others=>'0');foreign_i<=(others=>'0');
     crc_i<=(others=>'0');length_i<=(others=>'0');content_i<=(others=>'0');duplicate_i<=(others=>'0');reorder_i<=(others=>'0');gap_i<=(others=>'0');protocol_i<=(others=>'0');stall_i<=(others=>'0');
    else reject_i<=reject_i+1;end if;
   end if;
   if armed_i='1' then
    proto:=stalled='1' and (raw_dv='0' or raw_data/=stalled_data);
    if proto then protocol_i<=protocol_i+1;content_bad<='1';end if;
    if raw_dv='1' and raw_ready='0' then stalled<='1';stalled_data<=raw_data;stall_i<=stall_i+1;else stalled<='0';end if;
    if disarm='1' then pending_disarm<='1';end if;
    if raw_dv='1' and raw_ready='1' then
     if in_frame='0' then
      idx:=0;frame_duplicate<='0';frame_reordered<='0';frame_header_bad<='1';frame_source<=(others=>'0');frame_gap<=(others=>'0');in_frame<='1';header<=(others=>(others=>'0'));crc<=CRC_INIT;
      if proto then content_bad<='1';else content_bad<='0';end if;
     else idx:=index;end if;
     if idx<7 then
      if raw_data/=x"55" then content_bad<='1';end if;
     elsif idx=7 then
      if raw_data/=x"D5" then content_bad<='1';end if;
     else
      crc<=crc_next(crc,raw_data);
      if idx<38 then header(idx-8)<=raw_data;
      elsif idx<size+8 then
       if unsigned(header(19))>10 then src:=0;else src:=to_integer(unsigned(header(19)));end if;
       word:=header(20)&header(21)&header(22)&header(23);run_rx:=unsigned(word);
       word:=header(24)&header(25)&header(26)&header(27);seq_rx:=unsigned(word);
       -- Header is complete at raw index38; last(src) is stable throughout
       -- this frame. Duplicate/reordered/invalid frames never consume this.
       if idx=38 then
        if seq_rx=last(src) then frame_duplicate<='1';else frame_duplicate<='0';end if;
        if seq_rx<last(src) then frame_reordered<='1';else frame_reordered<='0';end if;
        header_bad:=unsigned(header(19))>10;
        header_bad:=header_bad or mask(src)/='1' or run_rx/=run or seq_rx=0 or seq_rx>count;
      for k in 0 to 29 loop
       if header(k)/=virtual_byte(src,run,seq_rx,dst,size,k) then header_bad:=true;end if;
      end loop;
        if header_bad then frame_header_bad<='1';else frame_header_bad<='0';end if;
        frame_gap<=seq_rx-last(src)-1;
        for p in 0 to 10 loop
         if unsigned(header(19))=p then frame_source(p)<='1';else frame_source(p)<='0';end if;
        end loop;
       end if;
       if raw_data/=virtual_byte(src,run_rx,seq_rx,dst,size,idx-8) then content_bad<='1';end if;
      end if;
     end if;
     if idx<2047 then index<=idx+1;else content_bad<='1';end if;
    elsif raw_dv='0' and in_frame='1' then
     total_i<=total_i+1;
     diagnostic:=(header(12)=x"88" and header(13)=x"B5") or (header(14)=x"4B" and header(15)=x"44" and header(16)=x"31" and header(17)=x"31");
     if not diagnostic then foreign_i<=foreign_i+1;
     else
      header_bad:=unsigned(header(19))>10;
      if header_bad then src:=0;else src:=to_integer(unsigned(header(19)));end if;
      word:=header(20)&header(21)&header(22)&header(23);run_rx:=unsigned(word);
      word:=header(24)&header(25)&header(26)&header(27);seq_rx:=unsigned(word);
      if index>=39 then header_bad:=frame_header_bad='1';
      else
       header_bad:=header_bad or mask(src)/='1' or run_rx/=run or seq_rx=0 or seq_rx>count;
      for k in 0 to 29 loop
       if header(k)/=virtual_byte(src,run,seq_rx,dst,size,k) then header_bad:=true;end if;
      end loop;
      end if;
      bad_frame:=header_bad or content_bad='1' or proto or index/=size+12 or crc/=CRC_RESIDUE;
      if header_bad or content_bad='1' then content_i<=content_i+1;end if;
      if index/=size+12 then length_i<=length_i+1;end if;
      if crc/=CRC_RESIDUE then crc_i<=crc_i+1;end if;
      if not bad_frame then
       if frame_duplicate='1' then duplicate_i<=duplicate_i+1;bad_frame:=true;
       elsif frame_reordered='1' then reorder_i<=reorder_i+1;bad_frame:=true;
       else
        gap_i<=gap_i+resize(frame_gap,64);good_i<=good_i+1;
        -- Complete valid frames necessarily passed payload index38. The
        -- registered source select never bypasses final CRC/header checks.

       end if;
      end if;
      if bad_frame then bad_i<=bad_i+1;end if;
     end if;
     in_frame<='0';index<=0;content_bad<='0';crc<=CRC_INIT;
     if pending_disarm='1' or disarm='1' then armed_i<='0';end if;
    elsif raw_dv='0' and in_frame='0' and (pending_disarm='1' or disarm='1') then armed_i<='0';end if;
   end if;
  end if;
 end if;end process;
end architecture;
