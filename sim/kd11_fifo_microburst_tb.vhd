-- Production fifo_priority/fifo_packet, synthetic16-byte fabric bursts.
-- Tests the queue mechanism; not replay of the unknown physical launch phases.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity kd11_fifo_microburst_tb is
 generic(KBYTES:positive:=4;BATCH:positive:=7;OUT_PERIOD_NS:positive:=8;PHASE_NS:natural:=0);
end;
architecture tb of kd11_fifo_microburst_tb is
 constant TOTAL:positive:=14;constant LENGTH:positive:=1518;constant WORDS:positive:=(LENGTH+15)/16;
 signal ic,oc,rst,wr,keep,ov,valid,last,ready:std_logic:='0';signal done:boolean:=false;
 signal din:std_logic_vector(127 downto 0):=(others=>'0');signal dout:std_logic_vector(7 downto 0);
 signal nl:integer range 0 to 16:=0;signal cause:std_logic_vector(2 downto 0);signal fault:std_logic_vector(63 downto 0);
 signal drops,received:natural:=0;signal gap:natural range 0 to 20:=0;
 function payload(id,offset:natural) return std_logic_vector is begin
  if offset=0 then return std_logic_vector(to_unsigned(id,8));
  else return std_logic_vector(to_unsigned((id*31+offset) mod 256,8));end if;
 end;
begin
 ic<=not ic after 4 ns when not done else '0';
 process begin wait for PHASE_NS*1 ns;while not done loop wait for OUT_PERIOD_NS*1 ns/2;oc<=not oc;end loop;wait;end process;
 ready<='1' when gap=0 else '0';
 fifo:entity work.fifo_priority
 generic map(INPUT_BYTES=>16,OUTPUT_BYTES=>1,META_WIDTH=>0,BUFF_HI_KBYTES=>0,BUFF_LO_KBYTES=>KBYTES,MAX_PACKETS=>16,MAX_PKT_BYTES=>1522,EVENT_TRACE=>false)
 port map(in_clk=>ic,in_data=>din,in_nlast=>nl,in_last_keep=>keep,in_last_hipri=>'0',in_precommit=>'0',in_write=>wr,
 in_overflow=>ov,in_pct_full=>open,in_reset=>open,out_clk=>oc,out_data=>dout,out_meta=>open,out_nlast=>open,
 out_last=>last,out_valid=>valid,out_ready=>ready,out_hipri=>open,out_reset=>open,async_pause=>'0',reset_p=>rst,
 low_reject_cause=>cause,low_first_fault=>fault);
 process(ic) begin if rising_edge(ic) and rst='0' then
  assert (ov='1')=(cause/="000") report "Overflow/cause mismatch" severity failure;
  if ov='1' then assert cause="001" report "Expected data-capacity overflow only" severity failure;drops<=drops+1;end if;
 end if;end process;
 process(oc)
  variable offset,id:natural:=0;variable previous:integer:=-1;
 begin if rising_edge(oc) then
  if rst='1' then gap<=0;offset:=0;previous:=-1;received<=0;
  else
   if gap>0 then gap<=gap-1;end if;
   if valid='1' and ready='1' then
    if offset=0 then id:=to_integer(unsigned(dout));assert id<TOTAL and integer(id)>previous report "Duplicate/reorder/ID" severity failure;end if;
    assert dout=payload(id,offset) report "Corrupt delivered payload" severity failure;
    if last='1' then assert offset=LENGTH-1 report "Truncated output" severity failure;previous:=id;offset:=0;received<=received+1;gap<=20;
    else assert offset<LENGTH-1 report "Missing end marker" severity failure;offset:=offset+1;end if;
   end if;
  end if;
 end if;end process;
 process
  procedure cycles(n:natural) is begin for i in 1 to n loop wait until falling_edge(ic);end loop;end;
  procedure send(id:natural) is begin
   for w in 0 to WORDS-1 loop
    wr<='1';for lane in 0 to 15 loop din(127-8*lane downto 120-8*lane)<=payload(id,16*w+lane);end loop;
    if w=WORDS-1 then keep<='1';nl<=LENGTH mod 16;else keep<='0';nl<=0;end if;cycles(1);
   end loop;
   wr<='0';keep<='0';nl<=0;cycles(1);
  end;
 begin
  assert (KBYTES=4 or KBYTES=16) and (BATCH=1 or BATCH=7) and (OUT_PERIOD_NS=8 or OUT_PERIOD_NS=15) severity failure;
  rst<='1';cycles(20);rst<='0';cycles(100);
  for group_id in 0 to TOTAL/BATCH-1 loop
   for k in 0 to BATCH-1 loop send(group_id*BATCH+k);end loop;
   cycles(25000); -- fully drain between synthetic bursts
  end loop;
  cycles(1000);
  assert received+drops=TOTAL report "Exact offered=delivered+overflow conservation" severity failure;
  if BATCH=1 or KBYTES=16 then assert drops=0 report "Paced/large-buffer control lost frames" severity failure;
  else assert drops>0 and fault(63)='1' report "4KiB burst did not expose data headroom" severity failure;end if;
  report "RESULT kbytes="&integer'image(KBYTES)&" batch="&integer'image(BATCH)&" out_period_ns="&integer'image(OUT_PERIOD_NS)&" phase_ns="&integer'image(PHASE_NS)&" offered="&integer'image(TOTAL)&" received="&integer'image(received)&" drops="&integer'image(drops);
  report "PASS actual production FIFO synthetic burst capacity and payload conservation. All tests completed.";
  done<=true;wait;
 end process;
 process begin wait for 5 ms;assert done report "Watchdog" severity failure;wait;end process;
end;
