library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
entity cdc_watchdog_tb is end;
architecture tb of cdc_watchdog_tb is
 signal wc,rc:std_logic:='0';signal wrun:std_logic:='1';signal rst:std_logic:='1';
 signal di,dout:std_logic_vector(7 downto 0);signal wr,last,ov,ready,ir,orr,ol:std_logic:='0';
 signal watchdog_seen:boolean:=false;signal allow_watchdog:boolean:=false;signal scored:natural:=0;
begin
 process begin wait for 4.03 ns;if wrun='1' then wc<=not wc;end if;end process;
 rc<=not rc after 6.7 ns;
 u:entity work.fifo_packet generic map(INPUT_BYTES=>1,OUTPUT_BYTES=>1,BUFFER_KBYTES=>1,
 FLUSH_TIMEOUT=>24,MAX_PACKETS=>4,MAX_PKT_BYTES=>64,TEST_MODE=>true)
 port map(in_clk=>wc,in_data=>di,in_last_commit=>last,in_last_revert=>'0',in_write=>wr,
 in_reset=>ir,in_overflow=>open,in_hfull=>open,in_qfull=>open,in_pct_full=>open,
 out_clk=>rc,out_data=>dout,out_nlast=>open,out_pkt_meta=>open,out_last=>ol,out_valid=>ov,
 out_ready=>ready,out_reset=>orr,out_overflow=>open,out_hfull=>open,out_qfull=>open,reset_p=>rst);
 process(rc)
 begin if rising_edge(rc) then
 if allow_watchdog and orr='1' then watchdog_seen<=true;end if;
 if ready='1' and ov='1' then
 assert to_integer(unsigned(dout))=scored+16 report "Watchdog recovery data corruption" severity failure;
 assert (scored=7 and ol='1') or (scored<7 and ol='0') report "Watchdog recovery last mismatch" severity failure;
 scored<=scored+1;
 end if;end if;end process;
 process
 procedure send is begin
 for b in 0 to 7 loop
 wait until falling_edge(wc);di<=std_logic_vector(to_unsigned(b+16,8));wr<='1';if b=7 then last<='1';end if;
 end loop;wait until falling_edge(wc);wr<='0';last<='0';
 end;
 begin
 wait for 100 ns;rst<='0';wait for 300 ns;send;
 wait until ov='1';allow_watchdog<=true;wrun<='0';
 wait for 2 us;assert watchdog_seen report "Stale packet did not invoke watchdog" severity failure;
 assert ov='0' report "Stale packet survived flush" severity failure;
 -- The watchdog must release locally even though the RX clock is absent.
 assert orr='0' report "Output reset depends on stopped input clock" severity failure;
 wrun<='1';wait for 400 ns;ready<='1';send;wait for 500 ns;
 assert scored=8 report "Watchdog failed to recover exactly one packet" severity failure;
 report "All tests completed.";wait;
 end process;
end;
