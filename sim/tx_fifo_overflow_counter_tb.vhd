-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cfgbus_common.all;
entity tx_fifo_overflow_counter_tb is end;
architecture test of tx_fifo_overflow_counter_tb is
 signal clk,dc,rst,wr,keep,ov,ready,oval,olast,req,busy,valid,completed:std_logic:='0';
 signal done:boolean:=false;
 signal din,dout:std_logic_vector(7 downto 0):=(others=>'0');
 signal nl:integer range 0 to 1:=0;
 signal event_vec:std_logic_vector(0 downto 0);
 signal data:std_logic_vector(63 downto 0);
 signal gen:std_logic_vector(31 downto 0);
 signal cmd:cfgbus_cmd:=CFGBUS_CMD_NULL;
 signal ack:cfgbus_ack;
 signal pulses,received:natural:=0;
 signal offset:natural range 0 to 63:=0;
 signal last_id:natural:=0;
 signal seen:std_logic_vector(255 downto 0):=(others=>'0');
begin
 clk<=not clk after 4 ns when not done else '0';
 dc<=not dc after 5 ns when not done else '0';cmd.clk<=dc;cmd.reset_p<=rst;
 fifo:entity work.fifo_priority generic map(INPUT_BYTES=>1,OUTPUT_BYTES=>1,
 BUFF_HI_KBYTES=>0,BUFF_LO_KBYTES=>1,MAX_PACKETS=>4,MAX_PKT_BYTES=>64)
 port map(in_clk=>clk,in_data=>din,in_nlast=>nl,in_precommit=>'0',
 in_last_keep=>keep,in_last_hipri=>'0',in_write=>wr,in_overflow=>ov,
 in_pct_full=>open,in_reset=>open,out_clk=>clk,out_data=>dout,out_meta=>open,
 out_nlast=>open,out_last=>olast,out_valid=>oval,out_ready=>ready,
 out_hipri=>open,out_reset=>open,async_pause=>'0',reset_p=>rst);
 event_vec(0)<=ov;
 bank:entity work.diagnostic_event_bank generic map(COUNT=>1)
 port map(clk,dc,rst,event_vec,req,busy,valid,completed,gen,data);
 csr:entity work.diagnostic_cfgbus generic map(DEV_ADDR=>6,COUNT=>1)
 port map(cmd,ack,busy,valid,gen,data,req);
 process(clk) variable id:natural;
 begin if rising_edge(clk) then
  if rst='1' then pulses<=0;received<=0;offset<=0;seen<=(others=>'0');last_id<=0;
  else
   if ov='1' then pulses<=pulses+1;end if;
   if oval='1' and ready='1' then
    id:=to_integer(unsigned(dout));
    if offset=0 then
     assert seen(id)='0' report "duplicate accepted packet" severity failure;
     seen(id)<='1';last_id<=id;
    else assert id=last_id report "payload corruption" severity failure;end if;
    if olast='1' then
     assert offset=63 report "truncated or oversized frame" severity failure;
     received<=received+1;offset<=0;
    else assert offset<63 severity failure;offset<=offset+1;end if;
   end if;
  end if;
 end if;end process;
 process
 procedure tick is begin wait until rising_edge(dc);wait for 1 ns;end;
 procedure rd(a:natural;expected:natural) is begin
  cmd.regaddr<=a;cmd.rdcmd<='1';tick;
  assert ack.rdack='1' and ack.rderr='0' and unsigned(ack.rdata)=expected
   report "real FIFO lifetime CSR mismatch" severity failure;
  cmd.rdcmd<='0';tick;
 end;
 procedure capture(expected_gen:natural) is variable finished:boolean:=false;
 begin
  cmd.regaddr<=0;cmd.wdata<=x"00000001";cmd.wstrb<="0001";cmd.wrcmd<='1';tick;cmd.wrcmd<='0';
  for i in 1 to 40 loop tick;if completed='1' then finished:=true;exit;end if;end loop;
  assert finished and valid='1' severity failure;
  rd(1,expected_gen);rd(4,pulses);rd(5,0);
 end;
 procedure send(id:natural) is begin
  wait until falling_edge(clk);
  for b in 0 to 63 loop
   wr<='1';din<=std_logic_vector(to_unsigned(id,8));
   if b=63 then nl<=1;keep<='1';else nl<=0;keep<='0';end if;
   wait until falling_edge(clk);
  end loop;
  wr<='0';nl<=0;keep<='0';
  for i in 1 to 4 loop wait until falling_edge(clk);end loop;
 end;
 variable dropped:natural;
 begin
 rst<='1';wait for 31 ns;rst<='0';cmd.devaddr<=6;wait for 500 ns;
 -- Queue is stopped: descriptor capacity forces real overflow pulses.
 for id in 1 to 12 loop send(id);end loop;
 wait for 300 ns;assert pulses>0 and pulses<12 and received=0 severity failure;
 dropped:=pulses;capture(1);capture(2);
 ready<='1';wait for 10 us;
 assert received+pulses=12 and offset=0 report "accepted + dropped != offered" severity failure;
 assert pulses=dropped severity failure;
 capture(3);rd(4,dropped); -- drain/reads must not consume history
 send(99);wait for 2 us;
 assert received+pulses=13 and seen(99)='1' and pulses=dropped
  report "output failed recovery" severity failure;
 capture(4);
 report "Conserved real FIFO packets: offered=13 dropped=" & integer'image(dropped) & " accepted=" & integer'image(received);
 report "All tests completed.";done<=true;wait;
 end process;
end;
