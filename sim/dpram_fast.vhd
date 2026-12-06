-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
-- Functional simulation only. Never included by synthesis scripts.
-- Match SatCat5 7-series small SelectRAM: zero INIT,100ps writes,registered reads.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
architecture fast_functional of dpram is
 type memory_t is array(0 to 2**AWIDTH-1) of std_logic_vector(DWIDTH-1 downto 0);
 shared variable mem:memory_t:=(others=>(others=>'0'));
 signal write_toggle:std_logic:='0';
 signal write_address:unsigned(AWIDTH-1 downto 0):=(others=>'0');
 signal write_value:std_logic_vector(DWIDTH-1 downto 0):=(others=>'0');
 signal rd_reg,wr_reg:std_logic_vector(DWIDTH-1 downto 0):=(others=>'0');
begin
 small:if AWIDTH<8 generate
  -- Event only for a committed word, not for every bit of the whole array.
  -- Keep the vendor100ps write delay and old-data read at the write edge.
  process(write_toggle) begin
   if write_toggle'event then mem(to_integer(write_address)):=write_value;end if;
  end process;
  process(wr_clk) begin if rising_edge(wr_clk) then
   if wr_en='1' then
    write_address<=wr_addr;write_value<=wr_val;write_toggle<=not write_toggle after 100 ps;
   end if;
   if SIMTEST and not TRIPORT then wr_reg<=(others=>'0');
   elsif SIMTEST and wr_en='1' then wr_reg<=(others=>'X');
   elsif is_x(std_logic_vector(wr_addr)) then wr_reg<=(others=>'X');
   else wr_reg<=mem(to_integer(wr_addr));end if;
  end if;end process;
  process(rd_clk) begin if rising_edge(rd_clk) then
   if SIMTEST and rd_en='0' then rd_reg<=(others=>'X');
   elsif is_x(std_logic_vector(rd_addr)) then rd_reg<=(others=>'X');
   else rd_reg<=mem(to_integer(rd_addr));end if;
  end if;end process;
 end generate;
 large:if AWIDTH>7 generate
  u:entity work.infer_dpram generic map(AWIDTH=>AWIDTH,DWIDTH=>DWIDTH,SIMTEST=>SIMTEST,TRIPORT=>TRIPORT)
  port map(wr_clk=>wr_clk,wr_addr=>wr_addr,wr_en=>wr_en,wr_val=>wr_val,wr_rval=>wr_reg,
  rd_clk=>rd_clk,rd_addr=>rd_addr,rd_en=>rd_en,rd_val=>rd_reg);
 end generate;
 rd_val<=rd_reg;wr_rval<=wr_reg;
end;
