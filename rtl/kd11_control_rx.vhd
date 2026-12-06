-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
-- Raw Ethernet control tap, one pending request. Commit only after FCS/end.
-- Lane-local clock/reset; coherent CDC to SYS is a caller responsibility.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.eth_frame_common.all;
entity kd11_control_rx is
 generic(CONTROL_MAC:std_logic_vector(47 downto 0):=x"024B44313101");
 port(clk,reset:in std_logic;raw_data:in std_logic_vector(7 downto 0);raw_dv,raw_error:in std_logic;
  request_valid:out std_logic;request_ready:in std_logic;
  lane:out unsigned(2 downto 0);transaction:out unsigned(31 downto 0);
  host_mac:out std_logic_vector(47 downto 0);command:out std_logic_vector(255 downto 0);
  accepted,malformed,bad_crc,busy_drops,replay_drops,ignored:out unsigned(63 downto 0));
end entity;
architecture rtl of kd11_control_rx is
 type bytes_t is array(0 to 59) of std_logic_vector(7 downto 0);
 type transactions_t is array(0 to 7) of unsigned(31 downto 0);
 signal bytes:bytes_t:=(others=>(others=>'0'));
 signal last:transactions_t:=(others=>(others=>'0'));
 signal index:natural range 0 to 2047:=0;
 signal in_frame,invalid,pending:std_logic:='0';signal crc:crc_word_t:=CRC_INIT;
 signal count_accept,count_bad,count_crc,count_busy,count_replay,count_ignore:unsigned(63 downto 0):=(others=>'0');
begin
 request_valid<=pending;
 accepted<=count_accept;malformed<=count_bad;bad_crc<=count_crc;
 busy_drops<=count_busy;replay_drops<=count_replay;ignored<=count_ignore;
 process(clk) is
 variable idx,port_id:natural;variable dst,src:std_logic_vector(47 downto 0);
 variable tid:unsigned(31 downto 0);variable word:std_logic_vector(31 downto 0);
 variable good:boolean;
 begin if rising_edge(clk) then
  if reset='1' then
   index<=0;in_frame<='0';invalid<='0';pending<='0';crc<=CRC_INIT;last<=(others=>(others=>'0'));
   lane<=(others=>'0');transaction<=(others=>'0');host_mac<=(others=>'0');command<=(others=>'0');
   count_accept<=(others=>'0');count_bad<=(others=>'0');count_crc<=(others=>'0');
   count_busy<=(others=>'0');count_replay<=(others=>'0');count_ignore<=(others=>'0');
  else
   if pending='1' and request_ready='1' then pending<='0';end if;
   if raw_dv='1' then
    if in_frame='0' then idx:=0;in_frame<='1';invalid<=raw_error;bytes<=(others=>(others=>'0'));crc<=CRC_INIT;
    else idx:=index;if raw_error='1' then invalid<='1';end if;end if;
    if idx<7 then if raw_data/=x"55" then invalid<='1';end if;
    elsif idx=7 then if raw_data/=x"D5" then invalid<='1';end if;
    else
     crc<=crc_next(crc,raw_data);
     if idx<68 then bytes(idx-8)<=raw_data;end if;
    end if;
    if idx<2047 then index<=idx+1;else invalid<='1';end if;
   elsif in_frame='1' then
    in_frame<='0';index<=0;
    dst:=bytes(0)&bytes(1)&bytes(2)&bytes(3)&bytes(4)&bytes(5);
    src:=bytes(6)&bytes(7)&bytes(8)&bytes(9)&bytes(10)&bytes(11);
    word:=bytes(20)&bytes(21)&bytes(22)&bytes(23);tid:=unsigned(word);
    port_id:=to_integer(unsigned(bytes(19)));
    if dst/=CONTROL_MAC or bytes(12)/=x"88" or bytes(13)/=x"B6" then count_ignore<=count_ignore+1;
    elsif crc/=x"C704DD7B" then count_crc<=count_crc+1;
    else
     good:=index=72 and invalid='0' and raw_error='0' and
      bytes(14)=x"4B" and bytes(15)=x"44" and bytes(16)=x"43" and bytes(17)=x"54" and
      bytes(18)=x"01" and port_id<8 and tid/=0 and src/=x"000000000000" and src(40)='0';
     for j in 56 to 59 loop if bytes(j)/=x"00" then good:=false;end if;end loop;
     if not good then count_bad<=count_bad+1;
     elsif tid<=last(port_id) then count_replay<=count_replay+1;
     elsif pending='1' then count_busy<=count_busy+1;
     else
      lane<=to_unsigned(port_id,3);transaction<=tid;host_mac<=src;
      for j in 0 to 31 loop command(8*j+7 downto 8*j)<=bytes(24+j);end loop;
      last(port_id)<=tid;pending<='1';count_accept<=count_accept+1;
     end if;
    end if;
   end if;
  end if;
 end if;end process;
end architecture;
