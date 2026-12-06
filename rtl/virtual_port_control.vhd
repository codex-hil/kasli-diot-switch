-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
-- Lane-local decoder following virtual_command_mailbox. One-cycle pulses,
-- one recovery cycle between commands to preserve rising-edge semantics.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity virtual_port_control is
 port(clk,reset:in std_logic;
  command:in std_logic_vector(255 downto 0);command_valid:in std_logic;command_ready:out std_logic;
  generator_busy,analyzer_armed,analyzer_busy:in std_logic;
  start,stop,arm,disarm:out std_logic;
  run_id,frame_count,period_cycles,bad_crc_sequence:out unsigned(31 downto 0);
  frame_size:out unsigned(15 downto 0);destination:out std_logic_vector(47 downto 0);
  expected_sources:out std_logic_vector(10 downto 0);
  accepted,rejected:out unsigned(63 downto 0));
end entity;
architecture rtl of virtual_port_control is
 signal bubble:std_logic:='0';
 signal period_threshold:unsigned(31 downto 0):=(others=>'0');
 signal period_ok:std_logic:='0';
 signal phase:natural range 0 to 3:=0;
 signal captured:std_logic_vector(255 downto 0):=(others=>'0');
 signal p0,p1,p2,p3:unsigned(31 downto 0):=(others=>'0');
 signal sum0,sum1,total:unsigned(63 downto 0):=(others=>'0');
 signal accept_i,reject_i:unsigned(63 downto 0):=(others=>'0');
begin
 command_ready<='1' when phase=0 and bubble='0' and reset='0' else '0';accepted<=accept_i;rejected<=reject_i;
 process(clk) is
 variable op:natural;variable size:unsigned(15 downto 0);
 variable count,period,run,bad:unsigned(31 downto 0);
 variable product:unsigned(63 downto 0);variable ok:boolean;
 begin if rising_edge(clk) then
  start<='0';stop<='0';arm<='0';disarm<='0';bubble<='0';
  if reset='1' then
   period_threshold<=(others=>'0');period_ok<='0';
   phase<=0;captured<=(others=>'0');p0<=(others=>'0');p1<=(others=>'0');p2<=(others=>'0');p3<=(others=>'0');sum0<=(others=>'0');sum1<=(others=>'0');total<=(others=>'0');
   accept_i<=(others=>'0');reject_i<=(others=>'0');run_id<=(others=>'0');frame_count<=(others=>'0');
   period_cycles<=(others=>'0');bad_crc_sequence<=(others=>'0');frame_size<=(others=>'0');
   destination<=(others=>'0');expected_sources<=(others=>'0');
  elsif phase=0 then
   if command_valid='1' and bubble='0' then
    captured<=command;
    p0<=unsigned(command(55 downto 40))*unsigned(command(87 downto 72));
    p1<=unsigned(command(55 downto 40))*unsigned(command(103 downto 88));
    p2<=unsigned(command(71 downto 56))*unsigned(command(87 downto 72));
    p3<=unsigned(command(71 downto 56))*unsigned(command(103 downto 88));
    phase<=1;
   end if;
  elsif phase=1 then
   period_threshold<=resize(unsigned(captured(151 downto 136)),32)+24;
   sum0<=resize(p0,64)+shift_left(resize(p1,64),16);
   sum1<=shift_left(resize(p2,64),16)+shift_left(resize(p3,64),32);phase<=2;
  elsif phase=2 then
   if unsigned(captured(103 downto 72))>=period_threshold then period_ok<='1';else period_ok<='0';end if;
   total<=sum0+sum1;phase<=3;
  else
   phase<=0;bubble<='1';op:=to_integer(unsigned(captured(7 downto 0)));
   run:=unsigned(captured(39 downto 8));count:=unsigned(captured(71 downto 40));
   period:=unsigned(captured(103 downto 72));bad:=unsigned(captured(135 downto 104));
   size:=unsigned(captured(151 downto 136));product:=total;
   ok:=unsigned(captured(255 downto 211))=0;
   if op=1 or op=3 then
    ok:=ok and run/=0 and count>=1 and count<=1000000 and (size=60 or size=512 or size=1514) and captured(199 downto 152)/=x"000000000000";
    if op=1 then ok:=ok and generator_busy='0' and period_ok='1' and product<=2000000000 and bad<=count;
    else ok:=ok and analyzer_armed='0' and analyzer_busy='0' and unsigned(captured(210 downto 200))/=0;end if;
   elsif op=2 or op=4 then
    ok:=ok and unsigned(captured(210 downto 8))=0;
   else ok:=false;end if;
   if ok then
    accept_i<=accept_i+1;
    if op=1 or op=3 then
     run_id<=run;frame_count<=count;period_cycles<=period;bad_crc_sequence<=bad;
     frame_size<=size;destination<=captured(199 downto 152);expected_sources<=captured(210 downto 200);
    end if;
    case op is when 1=>start<='1';when 2=>stop<='1';when 3=>arm<='1';when 4=>disarm<='1';when others=>null;end case;
   else reject_i<=reject_i+1;end if;
  end if;
 end if;end process;
end architecture;
