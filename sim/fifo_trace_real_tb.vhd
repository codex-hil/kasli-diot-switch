-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cfgbus_common.all;
entity fifo_trace_real_tb is generic(REQUEST_PRECOMMIT:boolean:=false;OUT_HALF_NS:positive:=4;EXTRA_DRAIN:boolean:=false;TRACE_ON:boolean:=true;STALL:boolean:=true;FRAME_BYTES:positive:=1514;KBYTES:positive:=4;MAX_PKTS:positive:=16;INPUT_BYTES:positive:=8);end;
architecture test of fifo_trace_real_tb is
 signal clk,dc,rst,wr,keep,ov,ready,oval,olast,req,busy,valid,completed:std_logic:='0';
 signal pc:std_logic;signal oc:std_logic:='0';signal done:boolean:=false;signal tv,tw,te,tu:std_logic;signal tc:natural range 0 to 64;signal tn,ti:natural range 0 to 63:=0;signal tr,tf:std_logic_vector(255 downto 0);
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
 pc<='1' when REQUEST_PRECOMMIT else '0';
 clk<=not clk after 4 ns when not done else '0';
 oc<=not oc after OUT_HALF_NS*1 ns when not done else '0';
 dc<=not dc after 5 ns when not done else '0';cmd.clk<=dc;cmd.reset_p<=rst;
 fifo:entity work.fifo_packet generic map(INPUT_BYTES=>INPUT_BYTES,OUTPUT_BYTES=>1,BUFFER_KBYTES=>KBYTES,MAX_PACKETS=>MAX_PKTS,MAX_PKT_BYTES=>FRAME_BYTES,EVENT_TRACE=>TRACE_ON)
 port map(in_clk=>clk,in_data=>din,in_nlast=>nl,in_precommit=>pc,in_last_commit=>keep,in_last_revert=>'0',in_write=>wr,in_overflow=>ov,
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
 procedure send(id:natural) is begin
  wait until falling_edge(clk);
  for b in 0 to (FRAME_BYTES+INPUT_BYTES-1)/INPUT_BYTES-1 loop
   wr<='1';for lane in 0 to INPUT_BYTES-1 loop din(8*lane+7 downto 8*lane)<=std_logic_vector(to_unsigned(id,8));end loop;
   if b=(FRAME_BYTES+INPUT_BYTES-1)/INPUT_BYTES-1 then
    if FRAME_BYTES mod INPUT_BYTES=0 then nl<=INPUT_BYTES;else nl<=FRAME_BYTES mod INPUT_BYTES;end if;keep<='1';
   else nl<=0;keep<='0';end if;
   wait until falling_edge(clk);
  end loop;
  wr<='0';nl<=0;keep<='0';
  for i in 1 to 4 loop wait until falling_edge(clk);end loop;
 end;
 variable starts_seen,commits_seen,rejects_seen,unsafe_seen,returns_seen:natural:=0;
 variable previous_tick:unsigned(63 downto 0):=(others=>'0');
 variable expected_free:natural:=134;
 variable dropped:natural;variable saved_fault:std_logic_vector(63 downto 0);
 begin
 rst<='1';wait for 31 ns;rst<='0';cmd.devaddr<=6;wait for 500 ns;
 -- Synthetic stall: drain one frame, then stop the downstream consumer.
 ready<='1';send(1);wait for 20 us;
 assert received=1 and pulses=0 severity failure;
 if STALL and not EXTRA_DRAIN then ready<='0';end if;wait for 100 ns;
 send(2);
 if STALL and EXTRA_DRAIN then
  wait until offset=256;wait until falling_edge(oc);ready<='0';expected_free:=166;
 end if;
 if not STALL then wait for 20 us;end if;
 send(3);
 if not STALL then wait for 20 us;end if;
 send(4);wait for 500 ns;
 if STALL then
 assert pulses=1 and seen_causes="001" report "Expected one data-only stall rejection" severity failure;
 assert low_fault(63)='1' and low_fault(49)='1' and low_fault(51)='1'
  and low_fault(48)='0' and low_fault(50)='0' severity failure;
 report "STALL_HEADROOM free=" & integer'image(to_integer(unsigned(low_fault(15 downto 0))))
  & " pending=" & integer'image(to_integer(unsigned(low_fault(31 downto 16))))
  & " allocating=" & integer'image(to_integer(unsigned(low_fault(47 downto 32))));
 assert unsigned(low_fault(15 downto 0))=expected_free and unsigned(low_fault(31 downto 16))=expected_free+1 and unsigned(low_fault(47 downto 32))=0 report "Controlled schedule differs from expected first-unsafe tuple" severity failure;
 if TRACE_ON then
 assert tv='1' and tu='1' and te='0' and tc>0 severity failure;
 assert unsigned(tf(79 downto 64))=expected_free and unsigned(tf(95 downto 80))=expected_free+1 severity failure;
 if tn=0 then ti<=63;else ti<=tn-1;end if;
 wait until rising_edge(clk);wait for 1 ns;
 assert tr(162)='1' and unsigned(tr(159 downto 128))=3 severity failure;
 assert unsigned(tr(63 downto 0))>=unsigned(tf(63 downto 0)) severity failure;
 assert tw='0' report "Directed scoreboard requires complete unwrapped history" severity failure;
 for j in 0 to tc-1 loop
  ti<=j;wait until rising_edge(clk);wait for 1 ns;
  if j>0 then assert unsigned(tr(63 downto 0))>previous_tick severity failure;end if;
  previous_tick:=unsigned(tr(63 downto 0));
  assert tr(255 downto 192)=x"0000000000000000" severity failure;
  if tr(160)='1' then
   assert unsigned(tr(159 downto 128))=starts_seen report "Trace frame ordinal/start mismatch" severity failure;
   starts_seen:=starts_seen+1;
  end if;
  if tr(161)='1' then commits_seen:=commits_seen+1;end if;
  if tr(162)='1' then rejects_seen:=rejects_seen+1;assert j=tc-1 severity failure;end if;
  if tr(164)='1' then unsafe_seen:=unsafe_seen+1;assert unsigned(tr(79 downto 64))=expected_free and unsigned(tr(95 downto 80))=expected_free+1 severity failure;end if;
  if tr(165)='1' then returns_seen:=returns_seen+1;end if;
 end loop;
 assert starts_seen=4 and commits_seen=3 and rejects_seen=1 and unsafe_seen=1 and returns_seen>0 report "Directed input/event scoreboard failed" severity failure;
 report "TRACE scoreboard starts4 commits3 rejects1 unsafe1 credits=" & integer'image(returns_seen);
 report "TRACE first unsafe and rejected frame ordinal3 match real FIFO";
 else assert tv='0' and tc=0 severity failure;end if;
 saved_fault:=low_fault;ready<='1';wait for 40 us;
 assert received=3 and pulses=1 and offset=0 report "stall drain conservation" severity failure;
 send(99);wait for 20 us;
 assert received=4 and pulses=1 and seen(99)='1' and low_fault=saved_fault
  report "stall recovery or firstfault freeze failed" severity failure;
 report "PASS synthetic stalled real W8 low FIFO: offered5 accepted4 rejected1, CRC-free payload/drain/recovery";
 else
  wait for 20 us;
  assert received=4 and pulses=0 and low_fault=x"0000000000000000" severity failure;
  send(99);wait for 20 us;
  assert received=5 and pulses=0 and low_fault=x"0000000000000000" severity failure;
  report "PASS paced nonstalled real W8 low FIFO: offered5 accepted5 rejected0";
 end if;
 if not STALL then assert tv='0' and tu='0' severity failure;end if;
 report "All tests completed.";done<=true;wait;
 end process;
end;
