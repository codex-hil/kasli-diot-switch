library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
use work.switch_types.all;use work.ptp_types.all;
entity statistics_tb is end;
architecture tb of statistics_tb is
 signal rx,tx,st:std_logic:='0';signal req:std_logic:='0';signal e:port_error_t:=PORT_ERROR_NONE;
 signal mii,ovtx,ovrx,pkt,ptx,prx:unsigned(7 downto 0);
begin
 rx<=not rx after 4 ns;tx<=not tx after 3 ns;st<=not st after 11 ns;
 u:entity work.eth_statistics generic map(IO_BYTES=>1,COUNT_WIDTH=>32,SAFE_COUNT=>true)
 port map(stats_req_t=>req,bcst_bytes=>open,bcst_frames=>open,rcvd_bytes=>open,rcvd_frames=>open,
 sent_bytes=>open,sent_frames=>open,delta_freq=>open,port_rate=>(others=>'0'),port_status=>(others=>'0'),
 status_clk=>st,status_word=>open,err_port=>e,err_mii=>mii,err_ovr_tx=>ovtx,err_ovr_rx=>ovrx,
 err_pkt=>pkt,err_ptp_tx=>ptx,err_ptp_rx=>prx,rx_reset_p=>'0',rx_clk=>rx,rx_freq=>TFREQ_DISABLED,
 rx_data=>x"00",rx_nlast=>0,rx_write=>'0',tx_reset_p=>'0',tx_clk=>tx,tx_freq=>TFREQ_DISABLED,
 tx_nlast=>0,tx_write=>'0');
 process begin
 wait for 100 ns;e.ovr_tx<=not e.ovr_tx;e.pkt_err<=not e.pkt_err;
 wait for 200 ns;req<=not req;wait for 200 ns;
 assert ovtx=1 report "Overflow snapshot lost across clock domains" severity failure;
 assert pkt=1 and mii=0 report "Packet and PHY error sources confused" severity failure;
 req<=not req;wait for 200 ns;
 assert ovtx=0 and pkt=0 report "Error refresh failed to clear interval counters" severity failure;
 report "All tests completed.";wait;
 end process;
end;
