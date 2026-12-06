-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cfgbus_common.all;
entity fifo_trace_priority_link_tb is generic(REQUEST_PRECOMMIT:boolean:=false;OUT_HALF_NS:positive:=4;EXTRA_DRAIN:boolean:=false;TRACE_ON:boolean:=true;STALL:boolean:=true;FRAME_BYTES:positive:=1514;KBYTES:positive:=4;MAX_PKTS:positive:=16;INPUT_BYTES:positive:=8);end;
architecture test of fifo_trace_priority_link_tb is
 function binary(v:std_logic_vector) return string is
  variable result:string(1 to v'length);
 begin
  for i in 0 to v'length-1 loop
   if v(v'left-i)='1' then result(i+1):='1';elsif v(v'left-i)='0' then result(i+1):='0';else result(i+1):='X';end if;
  end loop;return result;
 end;
 signal clk,dc,rst,wr,keep,ov,ready,oval,olast,req,busy,valid,completed:std_logic:='0';
 signal trace_reset:std_logic;
 signal gr,begin_s,sv,sreject,sfull,tbusy,tdone,tvalid,treject,trequest:std_logic:='0';
 signal token:std_logic_vector(63 downto 0);signal terr:std_logic_vector(2 downto 0);signal reply:std_logic_vector(447 downto 0);signal target:natural range 0 to 63:=0;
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
 fifo:entity work.fifo_priority generic map(INPUT_BYTES=>INPUT_BYTES,OUTPUT_BYTES=>1,BUFF_HI_KBYTES=>0,BUFF_LO_KBYTES=>KBYTES,MAX_PACKETS=>MAX_PKTS,MAX_PKT_BYTES=>FRAME_BYTES,EVENT_TRACE=>true)
 port map(in_clk=>clk,in_data=>din,in_nlast=>nl,in_precommit=>'0',in_last_keep=>keep,in_last_hipri=>'0',in_write=>wr,in_overflow=>ov,
 low_reject_cause=>low_causes,low_first_fault=>low_fault,in_pct_full=>open,in_reset=>open,
 out_clk=>oc,out_data=>dout,out_meta=>open,out_nlast=>open,out_last=>olast,out_valid=>oval,out_ready=>ready,out_hipri=>open,out_reset=>open,async_pause=>'0',reset_p=>rst,
 trace_read_index=>ti,trace_read_data=>tr,trace_valid=>tv,trace_wrapped=>tw,trace_expired=>te,trace_unsafe_valid=>tu,trace_count=>tc,trace_next_index=>tn,trace_first_unsafe=>tf,trace_source_reset=>trace_reset);
 guard:entity work.fifo_trace_session_guard port map(dc,gr,trace_reset,begin_s,tbusy,sv,sreject,sfull,token);
 trace_link:entity work.fifo_trace_transport generic map(TIMEOUT_CYCLES=>128)
 port map(clk,dc,gr,trace_reset,sv,token,trequest,target,tv,tw,te,tc,tn,ti,tr,tbusy,tdone,tvalid,treject,terr,reply);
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
 procedure settle(n:natural) is begin for j in 1 to n loop tick;end loop;end;
 procedure new_session is begin begin_s<='1';tick;begin_s<='0';assert sv='1' severity failure;end;
 procedure read_row(i:natural) is variable complete:boolean:=false;
 begin
  target<=i;trequest<='1';tick;trequest<='0';
  for j in 1 to 160 loop tick;if tdone='1' then complete:=true;exit;end if;end loop;
  assert complete and tvalid='1' and terr="000" report "Combined row request failed" severity failure;
  assert unsigned(reply(325 downto 320))=i and reply(423 downto 360)=token report "Combined reply identity failed" severity failure;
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
 procedure workload(base:natural) is begin
  ready<='1';send(base);wait for 20 us;assert received=1 severity failure;
  ready<='0';send(base+1);send(base+2);send(base+3);wait for 500 ns;
  assert pulses=1 and tv='1' and tu='1' severity failure;
 end;
 variable count_rows:natural;variable reject_rows,unsafe_rows:natural:=0;
 variable old_token:std_logic_vector(63 downto 0);
 begin
 gr<='1';rst<='1';wait for 31 ns;gr<='0';rst<='0';wait for 500 ns;
 workload(1);new_session;old_token:=token;read_row(0);count_rows:=to_integer(unsigned(reply(268 downto 262)));
 assert count_rows>0 and count_rows<=64 and reply(275)='0' severity failure;
 for i in 0 to count_rows-1 loop
  read_row(i);report "TRACE_REPLY " & binary(reply);assert reply(423 downto 360)=old_token severity failure;
  if reply(162)='1' then reject_rows:=reject_rows+1;assert unsigned(reply(159 downto 128))=3 and i=count_rows-1 severity failure;end if;
  if reply(164)='1' then unsafe_rows:=unsafe_rows+1;assert unsigned(reply(79 downto 64))=134 and unsigned(reply(95 downto 80))=135 severity failure;end if;
 end loop;
 assert reject_rows=1 and unsafe_rows=1 report "Combined bulk history mismatch" severity failure;
 report "PASS realFIFO frozen history bulk-read through guard and two mailboxes";
 -- Reset source during another read: old bulk must be abandoned.
 target<=0;trequest<='1';tick;trequest<='0';rst<='1';wait for 100 ns;
 assert sv='0' and tvalid='0' severity failure;
 wait for 200 ns;rst<='0';wait for 500 ns;
 assert sv='0' and token=old_token severity failure;
 workload(11);new_session;assert token/=old_token severity failure;read_row(0);
 assert reply(423 downto 360)=token and reply(423 downto 360)/=old_token severity failure;
 ready<='1';wait for 50 us;assert received=3 and pulses=1 and offset=0 severity failure;
 report "PASS source reset aborts old bulk; fresh history has new session and exact drain";
 report "All tests completed.";done<=true;wait;
 end process;
end;
