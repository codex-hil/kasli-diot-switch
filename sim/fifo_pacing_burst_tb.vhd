-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
-- Synthetic fabric-input schedule, not PHY arrival replay.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity fifo_pacing_burst_tb is
 generic(BATCH:positive:=2; PHASE_NS:natural:=0);
end;
architecture tb of fifo_pacing_burst_tb is
 constant TOTAL:positive:=200;
 constant LENGTH:positive:=1514;
 constant WORDS:positive:=(LENGTH+7)/8;
 constant MEAN_CYCLES:positive:=3125; -- aggregate 40k frames/s at 125 MHz
 signal clk,oc,rst,wr,keep,ov,valid,last,ready:std_logic:='0';
 signal done:boolean:=false;
 signal din:std_logic_vector(63 downto 0):=(others=>'0');
 signal dout:std_logic_vector(7 downto 0);
 signal nl:integer range 0 to 8:=0;
 signal cause:std_logic_vector(2 downto 0);
 signal fault:std_logic_vector(63 downto 0);
 signal drops,received:natural:=0;
 signal gap:natural range 0 to 24:=0;
 signal tv,tw,te,tu:std_logic;
 signal tc:natural range 0 to 64;
 signal ti,tn:natural range 0 to 63:=0;
 signal tr,tf:std_logic_vector(255 downto 0);
 function payload(id,offset:natural) return std_logic_vector is
 begin
  if offset=0 then return std_logic_vector(to_unsigned(id,8));
  else return std_logic_vector(to_unsigned((id*31+offset) mod 256,8));end if;
 end;
begin
 clk<=not clk after 4 ns when not done else '0';
 process begin wait for PHASE_NS*1 ns;
  while not done loop wait for 4 ns;oc<=not oc;end loop;wait;
 end process;
 ready<='1' when gap=0 else '0';
 fifo:entity work.fifo_packet
 generic map(INPUT_BYTES=>8,OUTPUT_BYTES=>1,BUFFER_KBYTES=>4,MAX_PACKETS=>16,MAX_PKT_BYTES=>1536,EVENT_TRACE=>true)
 port map(in_clk=>clk,in_data=>din,in_nlast=>nl,in_last_commit=>keep,in_last_revert=>'0',in_write=>wr,
 in_reset=>open,in_overflow=>ov,in_hfull=>open,in_qfull=>open,in_pct_full=>open,
 out_clk=>oc,out_data=>dout,out_nlast=>open,out_pkt_meta=>open,out_last=>last,out_valid=>valid,out_ready=>ready,
 out_reset=>open,out_overflow=>open,out_hfull=>open,out_qfull=>open,reset_p=>rst,
 in_reject_cause=>cause,in_first_fault=>fault,trace_read_index=>ti,trace_read_data=>tr,
 trace_valid=>tv,trace_wrapped=>tw,trace_expired=>te,trace_unsafe_valid=>tu,
 trace_count=>tc,trace_next_index=>tn,trace_first_unsafe=>tf);
 process(clk) begin if rising_edge(clk) and rst='0' then
  assert (ov='1')=(cause/="000") report "Overflow classification mismatch" severity failure;
  if ov='1' then assert cause="001" report "Unexpected metadata rejection" severity failure;drops<=drops+1;end if;
 end if;end process;
 process(oc)
  variable offset,id:natural:=0;
  variable previous:integer:=-1;
 begin if rising_edge(oc) then
  if rst='1' then gap<=0;offset:=0;previous:=-1;received<=0;
  else
   if gap>0 then gap<=gap-1;end if;
   if valid='1' and ready='1' then
    if offset=0 then id:=to_integer(unsigned(dout));assert id<TOTAL and integer(id)>previous report "Duplicate/order/ID" severity failure;end if;
    assert dout=payload(id,offset) report "Payload corruption" severity failure;
    if last='1' then
     assert offset=LENGTH-1 report "Truncated/oversized frame" severity failure;
     previous:=id;offset:=0;received<=received+1;gap<=24; -- ideal FCS4+preamble8+IFG12 budget
    else assert offset<LENGTH-1 report "Missing terminal byte" severity failure;offset:=offset+1;end if;
   end if;
  end if;
 end if;end process;
 process
  procedure cycles(n:natural) is begin for i in 1 to n loop wait until falling_edge(clk);end loop;end;
  procedure send(id:natural) is begin
   for w in 0 to WORDS-1 loop
    wr<='1';for lane in 0 to 7 loop din(63-8*lane downto 56-8*lane)<=payload(id,8*w+lane);end loop;
    if w=WORDS-1 then keep<='1';nl<=LENGTH mod 8;else keep<='0';nl<=0;end if;
    cycles(1);
   end loop;
   wr<='0';keep<='0';nl<=0;cycles(1);
  end;
  variable event_bits:natural;
 begin
  assert TOTAL mod BATCH=0 and (BATCH=1 or BATCH=2 or BATCH=4 or BATCH=8 or BATCH=10) severity failure;
  rst<='1';cycles(20);rst<='0';cycles(80);
  for group_id in 0 to TOTAL/BATCH-1 loop
   for k in 0 to BATCH-1 loop send(group_id*BATCH+k);end loop;
   cycles(BATCH*(MEAN_CYCLES-WORDS-1));
  end loop;
  -- Every schedule contains exactly TOTAL*MEAN_CYCLES cycles including final idle.
  cycles(5000);
  assert received+drops=TOTAL report "Frame conservation" severity failure;
  if BATCH<=2 then
   assert drops=0 and tv='0' and tu='0' and fault=x"0000000000000000" report "Paced control unexpectedly rejected" severity failure;
  else
   assert drops>0 and tv='1' and tu='1' and te='0' report "Burst did not expose finite queue headroom" severity failure;
   assert fault(63)='1' and fault(49)='1' and fault(51)='1' and fault(48)='0' and fault(50)='0' severity failure;
   if tn=0 then ti<=63;else ti<=tn-1;end if;
   wait until rising_edge(clk);wait for 1 ns;
   assert tr(162)='1' report "Frozen history does not end at rejection" severity failure;
   report "FIRST_REJECT ordinal="&integer'image(to_integer(unsigned(tr(159 downto 128))))&" free="&integer'image(to_integer(unsigned(tr(79 downto 64))))&" pending="&integer'image(to_integer(unsigned(tr(95 downto 80))))&" first_unsafe_free="&integer'image(to_integer(unsigned(tf(79 downto 64))))&" first_unsafe_pending="&integer'image(to_integer(unsigned(tf(95 downto 80))));
  end if;
  report "RESULT batch="&integer'image(BATCH)&" phase="&integer'image(PHASE_NS)&" offered="&integer'image(TOTAL)&" received="&integer'image(received)&" drops="&integer'image(drops)&" schedule_cycles="&integer'image(TOTAL*MEAN_CYCLES);
  report "PASS synthetic same-average actualFIFO payload order conservation. All tests completed.";
  done<=true;wait;
 end process;
 process begin wait for 6 ms;assert done report "Watchdog" severity failure;wait;end process;
end;
