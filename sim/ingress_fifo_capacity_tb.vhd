library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity ingress_fifo_capacity_tb is end;
architecture tb of ingress_fifo_capacity_tb is
 signal iclk,oclk:std_logic:='0';signal rst:std_logic:='1';
 signal data:std_logic_vector(7 downto 0):=(others=>'0');
 signal wr,last,ready:std_logic:='0';
 type ints is array(0 to 1) of integer;
 signal drops,packets:ints:=(others=>0);
begin
 iclk<=not iclk after 4 ns;
 process begin wait for 2 ns;loop wait for 4 ns;oclk<=not oclk;end loop;end process;
 variants:for g in 0 to 1 generate
  signal ov,valid,olast:std_logic;signal nlast:integer range 0 to 8;
  signal od:std_logic_vector(63 downto 0);
 begin
  u:entity work.fifo_packet generic map(INPUT_BYTES=>1,OUTPUT_BYTES=>8,
   BUFFER_KBYTES=>2+2*g,MAX_PACKETS=>16,MAX_PKT_BYTES=>1536)
   port map(in_clk=>iclk,in_data=>data,in_last_commit=>last,in_last_revert=>'0',
    in_write=>wr,in_reset=>open,in_overflow=>ov,in_hfull=>open,in_qfull=>open,in_pct_full=>open,
    out_clk=>oclk,out_data=>od,out_nlast=>nlast,out_pkt_meta=>open,out_last=>olast,
    out_valid=>valid,out_ready=>ready,out_reset=>open,out_overflow=>open,
    out_hfull=>open,out_qfull=>open,reset_p=>rst);
  process(iclk) begin if rising_edge(iclk) then
   if rst='1' then drops(g)<=0;elsif ov='1' then drops(g)<=drops(g)+1;end if;
  end if;end process;
  process(oclk)
   variable offset,frame,bytes:integer:=0;
  begin if rising_edge(oclk) then
   if rst='1' then packets(g)<=0;offset:=0;
   elsif valid='1' and ready='1' then
    frame:=packets(g);if g=0 and frame=1 then frame:=2;end if;
    bytes:=8;if olast='1' then bytes:=nlast;end if;
    for k in 0 to bytes-1 loop
     assert od(63-8*k downto 56-8*k)=std_logic_vector(to_unsigned((17*frame+offset+k) mod 256,8))
      report "FIFO payload corruption" severity failure;
    end loop;
    offset:=offset+bytes;
    if olast='1' then
     assert offset=1518 report "FIFO frame length" severity failure;
     offset:=0;packets(g)<=packets(g)+1;
    end if;
   end if;
  end if;end process;
 end generate;
 process
  procedure wait_cycles(n:positive) is begin for k in 1 to n loop wait until falling_edge(iclk);end loop;end;
  procedure send(frame:integer) is begin
   for b in 0 to 1517 loop
    wait until falling_edge(iclk);data<=std_logic_vector(to_unsigned((17*frame+b) mod 256,8));wr<='1';
    if b=1517 then last<='1';else last<='0';end if;
   end loop;
   wait until falling_edge(iclk);wr<='0';last<='0';wait_cycles(20);
  end;
 begin
  wait_cycles(20);rst<='0';wait_cycles(50);
  send(0);send(1);wait_cycles(50);
  assert drops(0)=1 and drops(1)=0 report "Expected one2KiB drop and zero4KiB drops" severity failure;
  ready<='1';wait_cycles(1000);
  assert packets(0)=1 and packets(1)=2 report "Committed packets after drain" severity failure;
  send(2);wait_cycles(1000);
  assert packets(0)=2 and packets(1)=3 and drops(0)=1 and drops(1)=0
   report "FIFO recovery/conservation" severity failure;
  report "PASS controlled stall2KiB drops one frame;4KiB retains both; payload and recovery checked. Not hardware rootcause proof.";
  report "All tests completed.";wait;
 end process;
end;
