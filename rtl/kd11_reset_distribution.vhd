library ieee;use ieee.std_logic_1164.all;
library unisim;use unisim.vcomponents.all;
-- Isolated candidate: two protected sync stages plus explicit local hold.
-- Local hold adds one release edge. OR guarantees assertion while stopped.
entity kd11_reset_distribution is
 generic(GROUPS:positive:=16);
 port(clk,request:in std_logic;resets:out std_logic_vector(GROUPS-1 downto 0);admit:out std_logic);
end;
architecture rtl of kd11_reset_distribution is
 signal base:std_logic;signal hold,local_reset:std_logic_vector(GROUPS-1 downto 0);
 attribute DONT_TOUCH:string;
begin
 protected_reset:entity work.kd11_xpm_reset generic map(HOLD_MIN=>0)
  port map(in_reset_p=>request,out_reset_p=>base,out_clk=>clk);
 distribution:for p in 0 to GROUPS-1 generate
  attribute DONT_TOUCH of local_hold:label is "TRUE";
  attribute DONT_TOUCH of local_or:label is "TRUE";
 begin
  local_hold:FDRE generic map(INIT=>'1') port map(C=>clk,CE=>'1',D=>base,R=>'0',Q=>hold(p));
  local_or:LUT2 generic map(INIT=>X"E") port map(I0=>base,I1=>hold(p),O=>local_reset(p));
 end generate;
 resets<=local_reset;
 process(local_reset) variable allowed:std_logic;begin
  -- Admission uses protected reset outputs; no raw request release path.
  allowed:='1';
  for p in local_reset'range loop allowed:=allowed and not local_reset(p);end loop;
  admit<=allowed;
 end process;
end;
