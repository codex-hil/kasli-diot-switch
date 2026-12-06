library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
entity cdc_fifo_tb is generic(DEPTH_LOG2:positive:=4);end;
architecture tb of cdc_fifo_tb is
 signal wc,rc:std_logic:='0';signal wrun,rrun:std_logic:='1';signal rst:std_logic:='1';
 signal data,output:std_logic_vector(15 downto 0);signal valid,ready,ov,ordy:std_logic:='0';
 signal sent,received:natural:=0;signal drain:std_logic:='0';
begin
 process begin wait for 4.03 ns;if wrun='1' then wc<=not wc;end if;end process;
 process begin wait for 6.7 ns;if rrun='1' then rc<=not rc;end if;end process;
 u:entity work.fifo_smol_async generic map(IO_WIDTH=>16,DEPTH_LOG2=>DEPTH_LOG2)
 port map(in_clk=>wc,in_data=>data,in_valid=>valid,in_ready=>ready,in_early=>open,
 out_clk=>rc,out_data=>output,out_meta=>open,out_last=>open,out_valid=>ov,out_ready=>ordy,reset_p=>rst);
 process(wc,rst) variable seq:natural:=0;variable step:natural:=0;
 begin if rst='1' then seq:=0;step:=0;valid<='0';data<=(others=>'0');
 elsif rising_edge(wc) then
 if valid='1' and ready='1' then seq:=seq+1;end if;
 if ready='1' or valid='0' then
  if step mod 5=0 then valid<='0';else valid<='1';end if;
  data<=std_logic_vector(to_unsigned(seq mod 65536,16));
 end if;step:=step+1;
 end if;end process;
 process(rc,rst) variable step:natural:=0;
 begin if rst='1' then step:=0;ordy<='0';
 elsif rising_edge(rc) then
 if drain='1' or step mod 7<4 then ordy<='1';else ordy<='0';end if;step:=step+1;
 end if;end process;
 process(wc,rc,rst) variable ns,nr:natural:=0;
 begin if rst='1' then ns:=0;nr:=0;sent<=0;received<=0;
 else
 if rising_edge(wc) and valid='1' and ready='1' then ns:=ns+1;sent<=ns;end if;
 if rising_edge(rc) and ov='1' and ordy='1' then
 assert nr<ns report "FIFO replay/underflow" severity failure;
 assert unsigned(output)=to_unsigned(nr mod 65536,16) report "FIFO data corruption/reordering" severity failure;
 nr:=nr+1;received<=nr;
 end if;end if;end process;
 process
 begin
 wait for 100 ns;rst<='0';wait for 20 us;
 assert received>100 report "No asynchronous throughput" severity failure;
 rrun<='0';wait for 2 us;assert ready='0' report "FIFO failed to backpressure stopped reader" severity failure;
 rrun<='1';wait for 10 us;wrun<='0';drain<='1';wait for 2 us;
 assert sent=received report "FIFO failed to drain after writer stopped" severity failure;
 assert ov='0' report "FIFO nonempty after exact drain" severity failure;
 -- Common reset while the source clock is absent, then asynchronous release.
 rst<='1';wait for 1 ns;assert ready='0' and ov='0' severity failure;
 wait for 100 ns;rst<='0';wait for 2 us;assert ready='0' report "Stopped-domain reset released without clocks" severity failure;
 wrun<='1';drain<='0';wait for 20 us;assert received>100 severity failure;
 -- Repeat with the receiver clock stopped and queued data outstanding.
 rrun<='0';wait for 1 us;rst<='1';wait for 1 ns;assert ov='0' severity failure;
 wait for 100 ns;rst<='0';wait for 2 us;assert ov='0' severity failure;
 rrun<='1';wait for 20 us;wrun<='0';drain<='1';wait for 2 us;
 assert sent=received report "Post-reset packet replay/loss sent="&integer'image(sent)&" received="&integer'image(received) severity failure;
 report "All tests completed.";wait;
 end process;
end;
