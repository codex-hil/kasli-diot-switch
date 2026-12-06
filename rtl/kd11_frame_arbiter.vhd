-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
-- Two raw-frame streams with valid/ready. Sources retain valid/data on stalls.
-- Ownership is retained until selected valid falls; minimum12cycle output IFG.
library ieee;use ieee.std_logic_1164.all;
entity kd11_frame_arbiter is
 port(clk,reset:in std_logic;
  a_data,b_data:in std_logic_vector(7 downto 0);a_valid,b_valid:in std_logic;a_ready,b_ready:out std_logic;
  out_data:out std_logic_vector(7 downto 0);out_valid:out std_logic;out_ready:in std_logic);
end entity;
architecture rtl of kd11_frame_arbiter is
 type state_t is(IDLE,STREAM_A,STREAM_B,GAP);signal state:state_t:=IDLE;
 signal prefer_b:std_logic:='0';signal gap_left:natural range 0 to 11:=0;
 signal select_a,select_b:std_logic;
begin
 process(state,prefer_b,a_valid,b_valid,reset) begin
  select_a<='0';select_b<='0';
  if reset='0' then
   if state=STREAM_A then select_a<='1';elsif state=STREAM_B then select_b<='1';
   elsif state=IDLE then
    if a_valid='1' and (b_valid='0' or prefer_b='0') then select_a<='1';
    elsif b_valid='1' then select_b<='1';end if;
   end if;
  end if;
 end process;
 out_data<=a_data when select_a='1' else b_data when select_b='1' else x"00";
 out_valid<=(select_a and a_valid) or (select_b and b_valid);
 a_ready<=select_a and out_ready;b_ready<=select_b and out_ready;
 process(clk) begin if rising_edge(clk) then
  if reset='1' then state<=IDLE;prefer_b<='0';gap_left<=0;
  elsif state=IDLE then
   if select_a='1' then state<=STREAM_A;elsif select_b='1' then state<=STREAM_B;end if;
  elsif state=STREAM_A then
   if a_valid='0' then state<=GAP;gap_left<=11;prefer_b<='1';end if;
  elsif state=STREAM_B then
   if b_valid='0' then state<=GAP;gap_left<=11;prefer_b<='0';end if;
  else if gap_left=0 then state<=IDLE;else gap_left<=gap_left-1;end if;
  end if;
 end if;end process;
end architecture;
