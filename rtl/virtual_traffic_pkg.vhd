-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
-- Deterministic laboratory frame layout. Ethernet CRC is upstream SatCat5.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
package virtual_traffic_pkg is
 function virtual_byte(port_id:natural;run_id,sequence_id:unsigned(31 downto 0);
   destination:std_logic_vector(47 downto 0);size,index:natural) return std_logic_vector;
end package;
package body virtual_traffic_pkg is
 function virtual_byte(port_id:natural;run_id,sequence_id:unsigned(31 downto 0);
   destination:std_logic_vector(47 downto 0);size,index:natural) return std_logic_vector is
 variable value:unsigned(7 downto 0);variable idx_byte,port_byte:unsigned(7 downto 0);
 begin
  if index<6 then return destination(47-index*8 downto 40-index*8);end if;
  case index is
   when 6=>return x"02";when 7=>return x"56";when 8=>return x"50";
   when 9|10=>return x"00";when 11=>return std_logic_vector(to_unsigned(port_id,8));
   when 12=>return x"88";when 13=>return x"B5";
   when 14=>return x"4B";when 15=>return x"44";when 16=>return x"31";when 17=>return x"31";
   when 18=>return x"01";when 19=>return std_logic_vector(to_unsigned(port_id,8));
   when 20 to 23=>return std_logic_vector(run_id(31-(index-20)*8 downto 24-(index-20)*8));
   when 24 to 27=>return std_logic_vector(sequence_id(31-(index-24)*8 downto 24-(index-24)*8));
   when 28=>return std_logic_vector(to_unsigned(size/256,8));
   when 29=>return std_logic_vector(to_unsigned(size mod 256,8));
   when others=>
    idx_byte:=to_unsigned(index mod 256,8);port_byte:=to_unsigned(port_id mod 256,8);
    value:=shift_left(idx_byte,4)+idx_byte+shift_left(port_byte,5)-port_byte+run_id(7 downto 0)+sequence_id(7 downto 0);
    return std_logic_vector(value);
  end case;
 end function;
end package body;
