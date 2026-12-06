library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
entity fifo_headroom_replay_tb is
 generic(KBYTES:positive:=2;RELEASE_BYTE:integer:=-1;OUT_PHASE_NS:natural:=0);
end;
architecture tb of fifo_headroom_replay_tb is
 signal ic,oc:std_logic:='0';signal rst:std_logic:='1';signal finished:boolean:=false;
 signal paused:std_logic;
 signal wr,last,released,ov,valid,olast:std_logic:='0';
 signal di:std_logic_vector(7 downto 0):=(others=>'0');signal dout:std_logic_vector(63 downto 0);
 signal nlast:integer range 0 to 8;signal cause:std_logic_vector(2 downto 0);
 signal fault:std_logic_vector(63 downto 0);signal drops,received:integer:=0;
 function length(id:natural) return positive is begin if id=1 then return 168;elsif id=3 then return 64;else return 1518;end if;end;
begin
 paused<=not released;
 ic<=not ic after 4 ns when not finished else '0';
 process begin wait for OUT_PHASE_NS*1 ns;while not finished loop wait for 4 ns;oc<=not oc;end loop;wait;end process;
 u:entity work.fifo_packet generic map(INPUT_BYTES=>1,OUTPUT_BYTES=>8,BUFFER_KBYTES=>KBYTES,MAX_PACKETS=>16,MAX_PKT_BYTES=>1522)
 port map(in_clk=>ic,in_data=>di,in_last_commit=>last,in_last_revert=>'0',in_write=>wr,
 in_reset=>open,in_overflow=>ov,in_reject_cause=>cause,in_first_fault=>fault,
 in_hfull=>open,in_qfull=>open,in_pct_full=>open,out_clk=>oc,out_data=>dout,out_nlast=>nlast,
 out_pkt_meta=>open,out_last=>olast,out_valid=>valid,out_ready=>'1',out_reset=>open,
 out_overflow=>open,out_hfull=>open,out_qfull=>open,out_pause=>paused,reset_p=>rst);
 process(ic) begin if rising_edge(ic) and rst='0' then
  assert (ov='1')=(cause/="000") report "Overflow/cause mismatch" severity failure;
  if ov='1' then assert cause="001" report "Unexpected rejection cause" severity failure;drops<=drops+1;end if;
 end if;end process;
 process(oc)
  variable offset,id,bytes:natural:=0;
 begin if rising_edge(oc) and rst='0' and valid='1' then
  id:=received;if received=2 and drops=1 then id:=3;end if;
  assert id<=3 report "Unexpected output frame" severity failure;
  bytes:=8;if olast='1' then bytes:=nlast;end if;
  for k in 0 to bytes-1 loop
   assert dout(63-8*k downto 56-8*k)=std_logic_vector(to_unsigned((31*id+offset+k) mod 256,8)) report "Payload/order corruption" severity failure;
  end loop;
  offset:=offset+bytes;
  if olast='1' then assert offset=length(id) report "Output length" severity failure;offset:=0;received<=received+1;end if;
 end if;end process;
 process
  procedure cycles(n:positive) is begin for k in 1 to n loop wait until falling_edge(ic);end loop;end;
  procedure send(id:natural) is begin
   for b in 0 to length(id)-1 loop
    wait until falling_edge(ic);wr<='1';di<=std_logic_vector(to_unsigned((31*id+b) mod 256,8));
    if id=2 and b=RELEASE_BYTE then released<='1';end if;
    if b=length(id)-1 then last<='1';end if;
   end loop;
   wait until falling_edge(ic);wr<='0';last<='0';cycles(12);
  end;
 begin
  assert KBYTES=2 or KBYTES=4 severity failure;cycles(20);rst<='0';cycles(50);
  send(0);send(1);assert drops=0 report "Setup packets rejected" severity failure;
  send(2);cycles(10);
  if KBYTES=4 then assert drops=0 report "4KiB controlled backlog rejected" severity failure;end if;
  if KBYTES=2 and RELEASE_BYTE=-1 then
   assert drops=1 and unsigned(fault(15 downto 0))=45 and unsigned(fault(31 downto 16))=46 report "Did not reproduce hardware45/46 with controlled backlog" severity failure;
  end if;
  if drops=1 then
   assert fault(63)='1' and fault(49)='1' and fault(51)='1' and fault(48)='0' and fault(50)='0' severity failure;
  else assert fault=x"0000000000000000" severity failure;end if;
  assert drops<=1 severity failure;
  report "RESULT depth="&integer'image(KBYTES)&" release="&integer'image(RELEASE_BYTE)&" phase="&integer'image(OUT_PHASE_NS)&" drops="&integer'image(drops)&" free="&integer'image(to_integer(unsigned(fault(15 downto 0))))&" pending="&integer'image(to_integer(unsigned(fault(31 downto 16))));
  released<='1';cycles(1500);assert received=3-drops report "Drain conservation" severity failure;
  send(3);cycles(300);assert received=4-drops report "Recovery conservation" severity failure;
  report "PASS controlled realFIFO headroom backlog payload drain recovery. All tests completed.";finished<=true;wait;
 end process;
 process begin wait for 100 us;assert finished report "Watchdog" severity failure;wait;end process;
end;
