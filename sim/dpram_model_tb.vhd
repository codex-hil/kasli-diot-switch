library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity dpram_model_tb is end;
architecture tb of dpram_model_tb is
 signal wc:std_logic:='0';signal rc:std_logic:='0';signal we:std_logic:='0';
 signal wa,ra:unsigned(6 downto 0):=(others=>'0');
 signal data:std_logic_vector(16 downto 0):=(others=>'0');
 type results_t is array(0 to 13) of std_logic_vector(16 downto 0);
 signal vw,vr,fw,fr:results_t;
begin
 wc<=not wc after 4 ns;rc<=not rc after 5 ns;
 cases:for i in 0 to 13 generate
 constant aw:positive:=(i mod 7)+1;
 begin
 vendor:entity work.dpram(xilinx) generic map(AWIDTH=>aw,DWIDTH=>17,TRIPORT=>(i mod 2=0),SIMTEST=>(i>=7))
 port map(wr_clk=>wc,wr_addr=>wa(aw-1 downto 0),wr_en=>we,wr_val=>data,wr_rval=>vw(i),rd_clk=>rc,rd_addr=>ra(aw-1 downto 0),rd_val=>vr(i));
 fast:entity work.dpram(fast_functional) generic map(AWIDTH=>aw,DWIDTH=>17,TRIPORT=>(i mod 2=0),SIMTEST=>(i>=7))
 port map(wr_clk=>wc,wr_addr=>wa(aw-1 downto 0),wr_en=>we,wr_val=>data,wr_rval=>fw(i),rd_clk=>rc,rd_addr=>ra(aw-1 downto 0),rd_val=>fr(i));
 end generate;
 stimulus:process begin
 for i in 0 to 511 loop
  wait until falling_edge(wc);
  we<='1';wa<=to_unsigned(i mod 128,7);ra<=to_unsigned((i*7) mod 128,7);
  data<=std_logic_vector(to_unsigned((i*199) mod 131072,17));
 end loop;
 we<='0';wait for 100 ns;report "All tests completed.";wait;
 end process;
 check:process begin
 wait on wc,rc;wait for 1 ns;
 assert vr=fr report "Read mismatch against UNISIM" severity failure;
 assert vw=fw report "Write-port read mismatch against UNISIM" severity failure;
 end process;
end;
