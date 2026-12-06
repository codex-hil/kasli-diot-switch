library ieee;
use ieee.std_logic_1164.all;
library unisim;
use unisim.vcomponents.all;
entity kd11_xpm_reset is
 generic(HOLD_MIN:integer:=7);
 port(in_reset_p:in std_logic;out_reset_p:out std_logic;out_clk:in std_logic);
end entity;
architecture candidate of kd11_xpm_reset is
 component xpm_cdc_async_rst is
  generic(DEST_SYNC_FF:integer:=4;INIT_SYNC_FF:integer:=0;RST_ACTIVE_HIGH:integer:=0);
  port(src_arst:in std_logic;dest_arst:out std_logic;dest_clk:in std_logic);
 end component;
 signal vendor_reset,protected_reset:std_logic;
 signal startup:std_logic_vector(1 downto 0):="11";
 attribute SHREG_EXTRACT:string;
 attribute SHREG_EXTRACT of startup:signal is "NO";
begin
 assert HOLD_MIN>=0 severity failure;
 vendor:xpm_cdc_async_rst generic map(DEST_SYNC_FF=>2,INIT_SYNC_FF=>1,RST_ACTIVE_HIGH=>1)
  port map(src_arst=>in_reset_p,dest_arst=>vendor_reset,dest_clk=>out_clk);
 startup0:FDRE generic map(INIT=>'1') port map(C=>out_clk,CE=>'1',D=>'0',R=>'0',Q=>startup(0));
 startup1:FDRE generic map(INIT=>'1') port map(C=>out_clk,CE=>'1',D=>startup(0),R=>'0',Q=>startup(1));
 protected_reset<=vendor_reset or startup(1);
 no_hold:if HOLD_MIN=0 generate out_reset_p<=protected_reset;end generate;
 with_hold:if HOLD_MIN>0 generate
  signal hold_pipe:std_logic_vector(HOLD_MIN-1 downto 0):=(others=>'1');
  attribute SHREG_EXTRACT of hold_pipe:signal is "NO";
  attribute KEEP:string;attribute KEEP of hold_pipe:signal is "TRUE";
 begin
  process(out_clk) begin
   if rising_edge(out_clk) then
    if protected_reset='1' then hold_pipe<=(others=>'1');
    else
     hold_pipe(0)<='0';
     for i in 1 to HOLD_MIN-1 loop hold_pipe(i)<=hold_pipe(i-1);end loop;
    end if;
   end if;
  end process;
  out_reset_p<=protected_reset or hold_pipe(HOLD_MIN-1);
 end generate;
end architecture;
