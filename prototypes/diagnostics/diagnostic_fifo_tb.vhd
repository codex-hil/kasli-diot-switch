-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity diagnostic_fifo_tb is end;
architecture test of diagnostic_fifo_tb is
 signal ic,oc,rst,wr,commit,revert,overflow,ready,valid,last,ir,orr:std_logic:='0';
 signal done:boolean:=false;
 signal din,dout:std_logic_vector(7 downto 0):=(others=>'0');
 signal nl:integer range 0 to 1;
 signal rxframes:natural:=0;
 signal events:std_logic_vector(1 downto 0);
 signal counts:std_logic_vector(127 downto 0);
begin
 ic<=not ic after 4 ns when not done else '0';
 oc<=not oc after 7 ns when not done else '0';
 fifo:entity work.fifo_packet
 generic map(INPUT_BYTES=>1,OUTPUT_BYTES=>1,BUFFER_KBYTES=>1,MAX_PACKETS=>2,MAX_PKT_BYTES=>128)
 port map(in_clk=>ic,in_data=>din,in_nlast=>1,in_last_commit=>commit,
  in_last_revert=>revert,in_write=>wr,in_reset=>ir,in_overflow=>overflow,
  in_hfull=>open,in_qfull=>open,in_pct_full=>open,out_clk=>oc,out_data=>dout,
  out_nlast=>nl,out_pkt_meta=>open,out_last=>last,out_valid=>valid,out_ready=>ready,
  out_reset=>orr,out_overflow=>open,out_hfull=>open,out_qfull=>open,reset_p=>rst);
 events(0)<=overflow;events(1)<=wr and revert;
 counters:entity work.event_counters generic map(2,64) port map(ic,rst,events,'0',open,counts);
 process(oc)
 variable bytes:natural:=0;
 begin
  if rising_edge(oc) then
   if orr='1' then rxframes<=0;bytes:=0;
   elsif valid='1' and ready='1' then
    assert dout=std_logic_vector(to_unsigned(rxframes,8)) report "reverted data escaped or accepted data corrupted" severity failure;
    bytes:=bytes+1;
    if last='1' then
     assert bytes=64 and nl=1 report "packet boundary corrupted" severity failure;
     rxframes<=rxframes+1;bytes:=0;
    end if;
   end if;
  end if;
 end process;
 process
 procedure tick is begin wait until rising_edge(ic);wait for 1 ns;end;
 procedure packet(id:natural;bad:boolean:=false) is begin
  for b in 0 to 63 loop
   wr<='1';din<=std_logic_vector(to_unsigned(id,8));commit<='0';revert<='0';
   if b=63 then if bad then revert<='1';else commit<='1';end if;end if;
   tick;
  end loop;
  wr<='0';commit<='0';revert<='0';tick;tick;
 end;
 begin
 rst<='1';wait for 40 ns;rst<='0';wait for 300 ns;
 for n in 0 to 5 loop packet(n);end loop;
 -- Explicit integrity reverts while full must not also count as overflow.
 packet(6,true);packet(7,true);wait for 100 ns;
 assert unsigned(counts(63 downto 0))=4 report "overflow must count rejected commits once per frame" severity failure;
 assert unsigned(counts(127 downto 64))=2 report "explicit revert count" severity failure;
 ready<='1';wait for 3 us;
 assert rxframes=2 report "accepted+overflow+reverted packet conservation" severity failure;
 assert unsigned(counts(63 downto 0))=4 report "drain changed ingress drops" severity failure;
 report "Conservation PASS: 8 offered = 2 drained + 4 overflow + 2 explicit revert" severity note;
 report "All tests completed." severity note;done<=true;wait;
 end process;
end;
