library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;use work.cfgbus_common.all;
entity fifo_fault_metadata_csr_tb is generic(MODE:natural:=0;DST_PHASE_NS:natural:=0);end;
architecture tb of fifo_fault_metadata_csr_tb is
 signal clk:std_logic:='0';signal rst:std_logic:='1';
 signal wr,last,revert,release_frames,paused,ov,valid,olast:std_logic:='0';
 signal data:std_logic_vector(7 downto 0):=(others=>'0');
 signal od:std_logic_vector(63 downto 0);signal nlast:integer range 0 to 8;
 signal cause:std_logic_vector(2 downto 0);signal drops,received:integer:=0;
 signal dc:std_logic:='0';signal cmd:cfgbus_cmd:=CFGBUS_CMD_NULL;signal reply:cfgbus_ack;
 signal events:std_logic_vector(7 downto 0);signal request,busy,v,completed:std_logic;
 signal gen:std_logic_vector(31 downto 0);signal snapshot:std_logic_vector(575 downto 0);signal fault:std_logic_vector(63 downto 0);
 signal edge_busy,edge_valid,edge_done,edge_req:std_logic;signal edge_gen:std_logic_vector(31 downto 0);signal edge_data:std_logic_vector(575 downto 0);
begin
 process begin wait for DST_PHASE_NS*1 ns;loop wait for 5 ns;dc<=not dc;end loop;end process;cmd.clk<=dc;cmd.reset_p<=rst;
 events<=cause&ov&"000"&(last and wr);
 bank:entity work.diagnostic_event_bank generic map(COUNT=>8,META_WIDTH=>64)
  port map(clk,cmd.clk,rst,events,request,busy,v,completed,gen,snapshot,fault);
 csr:entity work.diagnostic_cfgbus generic map(DEV_ADDR=>4,COUNT=>9,BASE_ADDR=>32,WINDOW_WORDS=>32)
  port map(cmd,reply,busy,v,gen,snapshot,request);
 clk<=not clk after 4 ns;paused<=not release_frames;
 edge_req<=not edge_busy;
 edge_bank:entity work.diagnostic_event_bank generic map(COUNT=>8,META_WIDTH=>64)
  port map(clk,dc,rst,events,edge_req,edge_busy,edge_valid,edge_done,edge_gen,edge_data,fault);
 process(dc) begin if rising_edge(dc) and rst='0' and edge_done='1' then
  if MODE=0 or MODE=2 then
   assert (edge_data(575)='1')=(unsigned(edge_data(319 downto 256))>0) report "Concurrent snapshot metadata/live counter mismatch" severity failure;
  else assert edge_data(575 downto 512)=x"0000000000000000" report "Unexpected first-fault metadata" severity failure;end if;
 end if;end process;
 u:entity work.fifo_packet generic map(INPUT_BYTES=>1,OUTPUT_BYTES=>8,BUFFER_KBYTES=>2,MAX_PACKETS=>16,MAX_PKT_BYTES=>1536)
 port map(in_clk=>clk,in_data=>data,in_last_commit=>last,in_last_revert=>revert,in_write=>wr,
 in_reset=>open,in_overflow=>ov,in_reject_cause=>cause,in_first_fault=>fault,in_hfull=>open,in_qfull=>open,in_pct_full=>open,
 out_clk=>clk,out_data=>od,out_nlast=>nlast,out_pkt_meta=>open,out_last=>olast,out_valid=>valid,
 out_ready=>'1',out_reset=>open,out_overflow=>open,out_hfull=>open,out_qfull=>open,out_pause=>paused,reset_p=>rst);
 process(clk)
 begin if rising_edge(clk) then
  if rst='1' then drops<=0;received<=0;
  else
   assert (ov='1')=(cause/="000") report "Cause/overflow conservation" severity failure;
   if ov='1' then
    if MODE=0 then assert cause="001" report "Expected data-only" severity failure;
    elsif MODE=1 then assert cause="010" report "Expected metadata-only" severity failure;
    elsif MODE=2 then assert cause="100" report "Expected both" severity failure;
    else assert false report "Revert emitted overflow" severity failure;end if;
    drops<=drops+1;
   end if;
   if valid='1' and olast='1' then received<=received+1;end if;
  end if;
 end if;end process;
 process
  procedure tick is begin wait until rising_edge(dc);wait for 1 ns;end;
  procedure read_word(reg:natural;variable word:out std_logic_vector(31 downto 0)) is begin
   cmd.devaddr<=4;cmd.regaddr<=32+reg;cmd.rdcmd<='1';tick;
   assert reply.rdack='1' and reply.rderr='0' report "CSR read failed" severity failure;
   word:=reply.rdata;cmd.rdcmd<='0';tick;
  end;
  procedure check_snapshot(commits,losses:integer;which:integer) is
   variable word,oldgen,low:std_logic_vector(31 downto 0);variable expected:integer;
  begin
   read_word(1,oldgen);cmd.devaddr<=4;cmd.regaddr<=32;cmd.wdata<=x"00000001";cmd.wstrb<="1111";cmd.wrcmd<='1';tick;cmd.wrcmd<='0';tick;
   for j in 0 to 199 loop read_word(0,word);exit when word(1 downto 0)="10";assert j<199 report "Snapshot timeout" severity failure;end loop;
   assert word(2)='0' report "CSR snapshot request unexpectedly rejected" severity failure;
   read_word(1,word);assert word/=oldgen report "Stale snapshot generation" severity failure;
   read_word(2,word);assert unsigned(word)=9 report "Wrong extended count" severity failure;
   for k in 0 to 7 loop
    expected:=0;if k=0 then expected:=commits;elsif k=4 or k=5+which then expected:=losses;end if;
    read_word(4+2*k,word);assert unsigned(word)=expected report "Extended counter mismatch" severity failure;
    read_word(5+2*k,word);assert word=x"00000000" report "Extended high word" severity failure;
   end loop;
   read_word(20,low);read_word(21,word);assert word&low=fault report "CSR metadata payload mismatch" severity failure;
   cmd.regaddr<=54;cmd.rdcmd<='1';tick;assert reply.rdack='0' and reply.rderr='1' report "Out-of-data read accepted" severity failure;cmd.rdcmd<='0';tick;
  end;
  procedure cycles(n:positive) is begin for k in 1 to n loop wait until falling_edge(clk);end loop;end;
  procedure send(bytes:positive;abort_frame:boolean:=false) is begin
   for b in 0 to bytes-1 loop
    wait until falling_edge(clk);wr<='1';data<=std_logic_vector(to_unsigned(b mod 256,8));
    if b=bytes-1 then
     if abort_frame then revert<='1';else last<='1';end if;
    end if;
   end loop;
   wait until falling_edge(clk);wr<='0';last<='0';revert<='0';cycles(20);
  end;
 begin
  assert MODE<=3 report "Unsupported cause test mode" severity failure;
  cycles(20);rst<='0';cycles(50);
  if MODE=0 then send(1518);send(1518);
  elsif MODE=1 then for k in 1 to 20 loop send(64);end loop;
  elsif MODE=2 then for k in 1 to 15 loop send(128);end loop;send(256);
  else send(1518,true);send(64,true);end if;
  cycles(50);
  if MODE=0 or MODE=2 then assert drops=1 severity failure;
  elsif MODE=1 then assert drops=5 severity failure;
  else assert drops=0 severity failure;end if;
  release_frames<='1';cycles(2000);
  if MODE=0 then assert received=1 severity failure;
  elsif MODE=1 or MODE=2 then assert received=15 severity failure;
  else assert received=0 severity failure;end if;
  if MODE=0 then check_snapshot(2,1,0);
  elsif MODE=1 then check_snapshot(20,5,1);
  elsif MODE=2 then check_snapshot(16,1,2);
  else check_snapshot(0,0,0);end if;
  rst<='1';cycles(30);rst<='0';cycles(50);
  assert cause="000" and drops=0 and received=0 report "Reset did not clear cause" severity failure;
  release_frames<='1';send(64);cycles(200);
  assert drops=0 and received=1 report "Post-reset recovery" severity failure;
  check_snapshot(1,0,0);
  report "PASS real FIFO coherent eight counters plus first-fault metadata CSR concurrent snapshots reset recovery";
  report "All tests completed.";wait;
 end process;
end;
