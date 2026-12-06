library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
use work.switch_types.all;use work.ptp_types.all;
entity statistics_snapshot_tb is end;
architecture tb of statistics_snapshot_tb is
 signal rx,tx,st:std_logic:='0';signal rst:std_logic:='1';signal req:std_logic:='0';
 signal rw,tw,rdone,tdone:std_logic:='0';signal rl,tl:integer range 0 to 1:=0;
 signal bb,bf,rb,rf,sb,sf:unsigned(31 downto 0);
begin
 rx<=not rx after 4 ns;tx<=not tx after 3 ns;st<=not st after 11 ns;
 u:entity work.eth_statistics generic map(IO_BYTES=>1,COUNT_WIDTH=>32,SAFE_COUNT=>true)
 port map(stats_req_t=>req,bcst_bytes=>bb,bcst_frames=>bf,rcvd_bytes=>rb,rcvd_frames=>rf,
 sent_bytes=>sb,sent_frames=>sf,delta_freq=>open,port_rate=>(others=>'0'),port_status=>(others=>'0'),
 status_clk=>st,status_word=>open,err_port=>PORT_ERROR_NONE,err_mii=>open,err_ovr_tx=>open,err_ovr_rx=>open,
 err_pkt=>open,err_ptp_tx=>open,err_ptp_rx=>open,rx_reset_p=>rst,rx_clk=>rx,rx_freq=>TFREQ_DISABLED,
 rx_data=>x"FF",rx_nlast=>rl,rx_write=>rw,tx_reset_p=>rst,tx_clk=>tx,tx_freq=>TFREQ_DISABLED,
 tx_nlast=>tl,tx_write=>tw);
 process procedure tick is begin wait until rising_edge(rx);wait for 1 ns;end;
 begin wait until rst='0';for i in 0 to 15 loop tick;end loop;
 for frame in 0 to 9 loop
  for b in 0 to 59 loop rw<='1';if b=59 then rl<=1;else rl<=0;end if;tick;end loop;
  rw<='0';rl<=0;for b in 0 to 15 loop tick;end loop;
 end loop;rdone<='1';wait;end process;
 process procedure tick is begin wait until rising_edge(tx);wait for 1 ns;end;
 begin wait until rst='0';for i in 0 to 15 loop tick;end loop;
 for frame in 0 to 7 loop
  for b in 0 to 63 loop tw<='1';if b=63 then tl<=1;else tl<=0;end if;tick;end loop;
  tw<='0';tl<=0;for b in 0 to 15 loop tick;end loop;
 end loop;tdone<='1';wait;end process;
 process begin wait for 100 ns;rst<='0';wait until rdone='1' and tdone='1';wait for 100 ns;
 req<='1';wait for 300 ns;
 assert rf=10 and rb=600 and bf=10 and bb=600 report "Coherent RX snapshot mismatch" severity failure;
 assert sf=8 and sb=512 report "Coherent TX snapshot mismatch" severity failure;
 req<='0';wait for 300 ns;
 assert rf=0 and rb=0 and bf=0 and bb=0 and sf=0 and sb=0 report "Interval counters failed to clear" severity failure;
 report "All tests completed.";wait;end process;
end;
