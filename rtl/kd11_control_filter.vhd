-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
-- Fixed14-register raw RX delay. Destination MAC is known before first output.
-- Drop every frame to the reserved control MAC, regardless of EtherType/FCS.
-- Feed original raw RX to control receiver; filtered RX goes to switch only.
library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
entity kd11_control_filter is
 generic(CONTROL_MAC:std_logic_vector(47 downto 0):=x"024B44313101");
 port(clk,reset:in std_logic;raw_data:in std_logic_vector(7 downto 0);raw_valid,raw_error:in std_logic;
  filtered_data:out std_logic_vector(7 downto 0);filtered_valid,filtered_error:out std_logic;
  dropped,forwarded:out unsigned(63 downto 0));
end entity;
architecture rtl of kd11_control_filter is
 type bytes_t is array(0 to 13) of std_logic_vector(7 downto 0);
 signal data:bytes_t:=(others=>(others=>'0'));signal valid,err:std_logic_vector(13 downto 0):=(others=>'0');
 signal active,drop_output,drop_current:std_logic:='0';signal index:natural range 0 to 14:=0;
 signal mac:std_logic_vector(47 downto 0):=(others=>'0');signal dc,fc:unsigned(63 downto 0):=(others=>'0');
begin
 filtered_data<=data(13);filtered_valid<=valid(13) and not drop_output;filtered_error<=err(13) and not drop_output;
 dropped<=dc;forwarded<=fc;
 process(clk) is variable idx:natural;variable address:std_logic_vector(47 downto 0);
 begin if rising_edge(clk) then
  if reset='1' then data<=(others=>(others=>'0'));valid<=(others=>'0');err<=(others=>'0');
   active<='0';drop_output<='0';drop_current<='0';index<=0;mac<=(others=>'0');dc<=(others=>'0');fc<=(others=>'0');
  else
   data(0)<=raw_data;valid<=valid(12 downto 0)&raw_valid;err<=err(12 downto 0)&raw_error;
   for i in 1 to 13 loop data(i)<=data(i-1);end loop;
   if raw_valid='1' then
    if active='0' then idx:=0;active<='1';drop_current<='0';else idx:=index;end if;
    if idx>=8 and idx<=13 then
     address:=mac(39 downto 0)&raw_data;mac<=address;
     if idx=13 then
      if address=CONTROL_MAC then drop_output<='1';drop_current<='1';dc<=dc+1;
      else drop_output<='0';end if;
     end if;
    end if;
    if idx<14 then index<=idx+1;end if;
   elsif active='1' then active<='0';index<=0;if drop_current='0' then fc<=fc+1;end if;
   end if;
  end if;
 end if;end process;
end architecture;
