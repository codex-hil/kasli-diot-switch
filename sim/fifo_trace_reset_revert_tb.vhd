-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cfgbus_common.all;
entity fifo_trace_reset_revert_tb is generic(RESET_PARTIAL:boolean:=false;OUT_HALF_NS:positive:=4;EXTRA_DRAIN:boolean:=false;TRACE_ON:boolean:=true;STALL:boolean:=true;FRAME_BYTES:positive:=1514;KBYTES:positive:=4;MAX_PKTS:positive:=16;INPUT_BYTES:positive:=8);end;
architecture test of fifo_trace_reset_revert_tb is
 signal clk,dc,rst,wr,keep,ov,ready,oval,olast,req,busy,valid,completed:std_logic:='0';
 signal rv:std_logic:='0';signal oc:std_logic:='0';signal done:boolean:=false;signal tv,tw,te,tu:std_logic;signal tc:natural range 0 to 64;signal tn,ti:natural range 0 to 63:=0;signal tr,tf:std_logic_vector(255 downto 0);
 signal din:std_logic_vector(8*INPUT_BYTES-1 downto 0):=(others=>'0');
 signal dout:std_logic_vector(7 downto 0):=(others=>'0');
 signal nl:integer range 0 to INPUT_BYTES:=0;
 signal event_vec:std_logic_vector(0 downto 0);
 signal low_fault:std_logic_vector(63 downto 0);signal low_causes,seen_causes:std_logic_vector(2 downto 0):=(others=>'0');
 signal data:std_logic_vector(63 downto 0);
 signal gen:std_logic_vector(31 downto 0);
 signal cmd:cfgbus_cmd:=CFGBUS_CMD_NULL;
 signal ack:cfgbus_ack;
 signal pulses,received:natural:=0;
 signal offset:natural range 0 to FRAME_BYTES-1:=0;
 signal last_id:natural:=0;
 signal seen:std_logic_vector(255 downto 0):=(others=>'0');
begin
 clk<=not clk after 4 ns when not done else '0';
 oc<=not oc after OUT_HALF_NS*1 ns when not done else '0';
 dc<=not dc after 5 ns when not done else '0';cmd.clk<=dc;cmd.reset_p<=rst;
 fifo:entity work.fifo_packet generic map(INPUT_BYTES=>INPUT_BYTES,OUTPUT_BYTES=>1,BUFFER_KBYTES=>KBYTES,MAX_PACKETS=>MAX_PKTS,MAX_PKT_BYTES=>FRAME_BYTES,EVENT_TRACE=>TRACE_ON)
 port map(in_clk=>clk,in_data=>din,in_nlast=>nl,in_precommit=>'0',in_last_commit=>keep,in_last_revert=>rv,in_write=>wr,in_overflow=>ov,
 in_reject_cause=>low_causes,in_first_fault=>low_fault,in_hfull=>open,in_qfull=>open,in_pct_full=>open,in_reset=>open,
 out_clk=>oc,out_data=>dout,out_pkt_meta=>open,out_nlast=>open,out_last=>olast,out_valid=>oval,out_ready=>ready,out_reset=>open,out_overflow=>open,out_hfull=>open,out_qfull=>open,reset_p=>rst,
 trace_read_index=>ti,trace_read_data=>tr,trace_valid=>tv,trace_wrapped=>tw,trace_expired=>te,trace_unsafe_valid=>tu,trace_count=>tc,trace_next_index=>tn,trace_first_unsafe=>tf);
 event_vec(0)<=ov;
 bank:entity work.diagnostic_event_bank generic map(COUNT=>1)
 port map(clk,dc,rst,event_vec,req,busy,valid,completed,gen,data);
 csr:entity work.diagnostic_cfgbus generic map(DEV_ADDR=>6,COUNT=>1)
 port map(cmd,ack,busy,valid,gen,data,req);
 process(clk) begin if rising_edge(clk) then
 if rst='1' then pulses<=0;seen_causes<=(others=>'0');
 elsif ov='1' then pulses<=pulses+1;seen_causes<=seen_causes or low_causes;end if;
 end if;end process;
 process(oc) variable id:natural;
 begin if rising_edge(oc) then
  if rst='1' then received<=0;offset<=0;seen<=(others=>'0');last_id<=0;
  else
   if oval='1' and ready='1' then
    id:=to_integer(unsigned(dout));
    if offset=0 then
     assert seen(id)='0' report "duplicate accepted packet" severity failure;
     seen(id)<='1';last_id<=id;
    else assert id=last_id report "payload corruption" severity failure;end if;
    if olast='1' then
     assert offset=FRAME_BYTES-1 report "truncated or oversized frame" severity failure;
     received<=received+1;offset<=0;
    else assert offset<FRAME_BYTES-1 severity failure;offset<=offset+1;end if;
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
 procedure send(id:natural;revert_frame:boolean:=false) is begin
  wait until falling_edge(clk);
  for b in 0 to (FRAME_BYTES+INPUT_BYTES-1)/INPUT_BYTES-1 loop
   wr<='1';for lane in 0 to INPUT_BYTES-1 loop din(8*lane+7 downto 8*lane)<=std_logic_vector(to_unsigned(id,8));end loop;
   if b=(FRAME_BYTES+INPUT_BYTES-1)/INPUT_BYTES-1 then
    if FRAME_BYTES mod INPUT_BYTES=0 then nl<=INPUT_BYTES;else nl<=FRAME_BYTES mod INPUT_BYTES;end if;
    if revert_frame then keep<='0';rv<='1';else keep<='1';rv<='0';end if;
   else nl<=0;keep<='0';end if;
   wait until falling_edge(clk);
   if revert_frame and TRACE_ON and b=175 then
    assert unsigned(tf(79 downto 64))=134 and unsigned(tf(95 downto 80))=135 report "Provisional unsafe was not captured before revert" severity failure;
   end if;
  end loop;
  wr<='0';nl<=0;keep<='0';rv<='0';
  for i in 1 to 4 loop wait until falling_edge(clk);end loop;
 end;
 variable starts_seen,commits_seen,rejects_seen,unsafe_seen,returns_seen:natural:=0;
 variable previous_tick:unsigned(63 downto 0):=(others=>'0');
 variable expected_free:natural:=134;
 variable dropped:natural;variable saved_fault:std_logic_vector(63 downto 0);
 begin
 rst<='1';wait for 31 ns;rst<='0';cmd.devaddr<=6;wait for 500 ns;
 ready<='0';
 if RESET_PARTIAL then
  send(1); -- committed frame plus next partial frame pending when reset arrives
  wait until falling_edge(clk);wr<='1';keep<='0';rv<='0';nl<=0;din<=(others=>'0');
  for j in 1 to 20 loop wait until falling_edge(clk);end loop;
  rst<='1';wr<='0';wait for 200 ns;
  assert tv='0' and tu='0' and tc=0 and tf=x"0000000000000000000000000000000000000000000000000000000000000000" severity failure;
  rst<='0';wait for 500 ns;ready<='1';send(99);wait for 30 us;
  assert received=1 and pulses=0 and seen(99)='1' and offset=0 report "Reset mid-packet recovery failed" severity failure;
  assert tv='0' and tu='0' and low_fault=x"0000000000000000" severity failure;
  report "PASS real FIFO reset discards queued+partial traffic and old trace epoch; fresh frame exact";
 else
  ready<='1';send(1);wait for 20 us;assert received=1 severity failure;
  ready<='0';send(2);send(3);send(4,true);wait for 500 ns;
  assert pulses=0 and tv='0' and tu='0' and low_fault=x"0000000000000000" severity failure;
  assert tf=x"0000000000000000000000000000000000000000000000000000000000000000" report "Revert did not discard provisional unsafe" severity failure;
  ready<='1';wait for 40 us;assert received=3 and seen(4)='0' and offset=0 severity failure;
  send(99);wait for 20 us;assert received=4 and seen(99)='1' and pulses=0 severity failure;
  report "PASS real FIFO unsafe134/135 reverted without rejection/freeze; drain and fresh frame exact";
 end if;
 report "All tests completed.";done<=true;wait;
 end process;
end;
