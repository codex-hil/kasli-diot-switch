library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity fifo_trace_row_reader_tb is end;
architecture test of fifo_trace_row_reader_tb is
 signal clk:std_logic:='0';signal rst,req,tv,tw,te:std_logic:='0';
 signal idx,mi,nxt:natural range 0 to 63:=0;signal count:natural range 0 to 64:=4;
 signal md:std_logic_vector(255 downto 0):=(others=>'0');
 signal busy,done,valid,rejected:std_logic;signal err:std_logic_vector(1 downto 0);signal result:std_logic_vector(319 downto 0);
begin
 clk<=not clk after 5 ns;
 dut:entity work.fifo_trace_row_reader port map(clk,rst,req,idx,tv,tw,te,count,nxt,mi,md,busy,done,valid,rejected,err,result);
 process(clk) begin if rising_edge(clk) then md<=(others=>'0');md(31 downto 0)<=std_logic_vector(to_unsigned(mi+100,32));md(255 downto 224)<=x"12345678";end if;end process;
 process
 procedure step is begin wait until rising_edge(clk);wait for 1 ns;end;
 procedure begin_read(i:natural) is begin idx<=i;req<='1';step;req<='0';end;
 begin
 rst<='1';step;rst<='0';
 begin_read(1);assert done='1' and valid='0' and err="01" severity failure;
 tv<='1';begin_read(4);assert done='1' and err="10" and valid='0' severity failure;
 begin_read(3);assert busy='1' and done='0' severity failure;
 idx<=0;req<='1';step;req<='0';assert rejected='1' and busy='1' and mi=3 severity failure;
 step;assert done='1' and valid='1' and err="00" and unsigned(result(31 downto 0))=103 severity failure;
 assert result(255 downto 224)=x"12345678" and unsigned(result(261 downto 256))=3 and unsigned(result(268 downto 262))=4 severity failure;
 assert result(277)='1' and result(287 downto 278)="0000000000" and unsigned(result(319 downto 288))=1 severity failure;
 -- Metadata changes invalidate both latency stages.
 for stage in 0 to 1 loop
  count<=4;begin_read(1);if stage=1 then step;end if;count<=3;step;
  assert done='1' and valid='0' and err="11" and result=(result'range=>'0') severity failure;
 end loop;
 count<=4;te<='1';begin_read(1);assert err="01" and valid='0' severity failure;te<='0';
 begin_read(1);rst<='1';step;assert busy='0' and valid='0' and done='0' and result=(result'range=>'0') severity failure;rst<='0';
 tw<='1';count<=64;nxt<=5;begin_read(63);step;step;
 assert valid='1' and unsigned(result(31 downto 0))=163 and result(275)='1' and unsigned(result(274 downto 269))=5 severity failure;
 assert unsigned(result(319 downto 288))=1 severity failure;
 rst<='1';step;assert valid='0' and result=(result'range=>'0') severity failure;
 report "All tests completed.";wait;
 end process;
end;
