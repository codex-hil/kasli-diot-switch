-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
-- Synthetic fabric-input schedule, not PHY arrival replay.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity fifo_two_ingress_burst_tb is
 generic(BATCH:positive:=1; PHASE_NS:natural:=0);
end;
architecture tb of fifo_two_ingress_burst_tb is
 constant TOTAL:positive:=200;
 constant LENGTH:positive:=1514;
 constant WORDS:positive:=(LENGTH+7)/8;
 constant MEAN_CYCLES:positive:=3125; -- aggregate 40k frames/s at 125 MHz
 signal clk,oc,rst,wr,keep,ov,valid,last,ready:std_logic:='0';
 type words_array is array(0 to 1) of std_logic_vector(63 downto 0);
 type tail_array is array(0 to 1) of integer range 0 to 8;
 type nat_array is array(0 to 1) of natural;
 signal idata:std_logic_vector(15 downto 0):=(others=>'0');
 signal iw,ik,iv,il,ir,iov,source_done:std_logic_vector(1 downto 0):=(others=>'0');
 signal od:words_array;signal tails:tail_array;
 signal ingress_drops:nat_array:=(others=>0);
 signal mux_select:integer range 0 to 1;
 signal arb_error:std_logic;
 signal fabric_frames,min_commit_gap,max_group:natural:=0;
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
 ingress:for src in 0 to 1 generate
  q:entity work.fifo_packet
  generic map(INPUT_BYTES=>1,OUTPUT_BYTES=>8,BUFFER_KBYTES=>4,MAX_PACKETS=>16,MAX_PKT_BYTES=>1536)
  port map(in_clk=>oc,in_data=>idata(8*src+7 downto 8*src),in_last_commit=>ik(src),in_last_revert=>'0',in_write=>iw(src),
   in_reset=>open,in_overflow=>iov(src),in_hfull=>open,in_qfull=>open,in_pct_full=>open,
   out_clk=>clk,out_data=>od(src),out_nlast=>tails(src),out_pkt_meta=>open,out_last=>il(src),out_valid=>iv(src),out_ready=>ir(src),
   out_reset=>open,out_overflow=>open,out_hfull=>open,out_qfull=>open,reset_p=>rst);
  process(oc) begin if rising_edge(oc) and rst='0' and iov(src)='1' then ingress_drops(src)<=ingress_drops(src)+1;end if;end process;
  process
   procedure cycles(n:natural) is begin for k in 1 to n loop wait until falling_edge(oc);end loop;end;
  begin
   wait until rst='0';cycles(80);
   for group_id in 0 to 100/BATCH-1 loop
    for k in 0 to BATCH-1 loop
     for b in 0 to LENGTH-1 loop
      iw(src)<='1';idata(8*src+7 downto 8*src)<=payload(src*100+group_id*BATCH+k,b);
      if b=LENGTH-1 then ik(src)<='1';end if;
      cycles(1);
     end loop;
     iw(src)<='0';ik(src)<='0';cycles(24); -- no faster than GbE framing budget
    end loop;
    cycles(BATCH*(6250-LENGTH-24)); -- exactly20kpps/source over group period
   end loop;
   source_done(src)<='1';wait;
  end process;
 end generate;
 arb:entity work.packet_round_robin generic map(INPUT_COUNT=>2,MAX_FRM_WORDS=>192)
 port map(in_last=>il,in_valid=>iv,in_ready=>ir,in_select=>mux_select,in_error=>arb_error,
  out_last=>keep,out_valid=>wr,out_ready=>'1',clk=>clk,reset_p=>rst);
 din<=od(mux_select);nl<=tails(mux_select);
 process(clk)
  type times_array is array(0 to TOTAL-1) of natural;
  variable commits:times_array:=(others=>0);
  variable now_cycle,n,min_gap,first:natural:=0;
 begin if rising_edge(clk) and rst='0' then
  now_cycle:=now_cycle+1;assert arb_error='0' report "Arbiter protocol violation" severity failure;
  if wr='1' and keep='1' then
   assert n<TOTAL severity failure;
   if n>0 then
    if n=1 or now_cycle-commits(n-1)<min_gap then min_gap:=now_cycle-commits(n-1);end if;
   end if;
   commits(n):=now_cycle;
   while commits(first)+6250<=now_cycle loop first:=first+1;end loop;
   if n-first+1>max_group then max_group<=n-first+1;end if;
   n:=n+1;fabric_frames<=n;min_commit_gap<=min_gap;
  end if;
 end if;end process;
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
  type prev_array is array(0 to 1) of integer;
  variable previous:prev_array:=(others=>-1);
  variable source_id:natural;
 begin if rising_edge(oc) then
  if rst='1' then gap<=0;offset:=0;previous:=(others=>-1);received<=0;
  else
   if gap>0 then gap<=gap-1;end if;
   if valid='1' and ready='1' then
    if offset=0 then id:=to_integer(unsigned(dout));source_id:=id/100;assert id<TOTAL and integer(id)>previous(source_id) report "Duplicate/per-source-order/ID" severity failure;end if;
    assert dout=payload(id,offset) report "Payload corruption" severity failure;
    if last='1' then
     assert offset=LENGTH-1 report "Truncated/oversized frame" severity failure;
     previous(source_id):=id;offset:=0;received<=received+1;gap<=24; -- ideal FCS4+preamble8+IFG12 budget
    else assert offset<LENGTH-1 report "Missing terminal byte" severity failure;offset:=offset+1;end if;
   end if;
  end if;
 end if;end process;
 process
  procedure cycles(n:natural) is begin for i in 1 to n loop wait until falling_edge(clk);end loop;end;
  variable event_bits:natural;
 begin
  assert TOTAL mod BATCH=0 and (BATCH=1 or BATCH=2 or BATCH=4 or BATCH=10) severity failure;
  rst<='1';cycles(20);rst<='0';cycles(80);
  wait until source_done="11";
  cycles(5000);
  assert received+drops=TOTAL report "Frame conservation" severity failure;
  assert ingress_drops(0)=0 and ingress_drops(1)=0 and fabric_frames=TOTAL report "Ingress/fabric loss" severity failure;
  if BATCH=1 then
   assert drops=0 and tv='0' and tu='0' and fault=x"0000000000000000" report "Paced control unexpectedly rejected" severity failure;
  elsif BATCH>=4 then
   assert drops>0 and tv='1' and tu='1' and te='0' report "Burst did not expose finite queue headroom" severity failure;
   assert fault(63)='1' and fault(49)='1' and fault(51)='1' and fault(48)='0' and fault(50)='0' severity failure;
   if tn=0 then ti<=63;else ti<=tn-1;end if;
   wait until rising_edge(clk);wait for 1 ns;
   assert tr(162)='1' report "Frozen history does not end at rejection" severity failure;
   report "FIRST_REJECT ordinal="&integer'image(to_integer(unsigned(tr(159 downto 128))))&" free="&integer'image(to_integer(unsigned(tr(79 downto 64))))&" pending="&integer'image(to_integer(unsigned(tr(95 downto 80))))&" first_unsafe_free="&integer'image(to_integer(unsigned(tf(79 downto 64))))&" first_unsafe_pending="&integer'image(to_integer(unsigned(tf(95 downto 80))));
  end if;
  report "FABRIC frames="&integer'image(fabric_frames)&" ingress_drop0="&integer'image(ingress_drops(0))&" ingress_drop1="&integer'image(ingress_drops(1))&" min_commit_gap_cycles="&integer'image(min_commit_gap)&" max_commits_in_50us="&integer'image(max_group);
  report "RESULT batch="&integer'image(BATCH)&" phase="&integer'image(PHASE_NS)&" offered="&integer'image(TOTAL)&" received="&integer'image(received)&" drops="&integer'image(drops)&" schedule_cycles="&integer'image(TOTAL*MEAN_CYCLES);
  report "PASS twoGbE ingress FIFOs arbiter egress payload order conservation. All tests completed.";
  done<=true;wait;
 end process;
 process begin wait for 6 ms;assert done report "Watchdog" severity failure;wait;end process;
end;
