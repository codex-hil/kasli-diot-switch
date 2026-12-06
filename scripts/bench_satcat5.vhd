library ieee;
use ieee.std_logic_1164.all;
use work.switch_types.all;
use work.cfgbus_common.all;
use work.ptp_types.all;
entity bench_satcat5 is
 generic (N: positive := 13; W: positive := 16);
 port (clk,rst: in std_logic; rx_clk,tx_clk: in std_logic_vector(N-1 downto 0);
 rx_data: in std_logic_vector(N*8-1 downto 0);
 rx_write,rx_last,rx_error,tx_ready: in std_logic_vector(N-1 downto 0);
 tx_data: out std_logic_vector(N*8-1 downto 0);
 tx_valid,tx_last: out std_logic_vector(N-1 downto 0);
 errors: out switch_errvec_t);
end;
architecture rtl of bench_satcat5 is
 signal ri: array_rx_m2s(N-1 downto 0);
 signal to_mac: array_tx_s2m(N-1 downto 0);
 signal ti: array_tx_m2s(N-1 downto 0);
begin
 g: for i in 0 to N-1 generate
 ri(i) <= (clk=>rx_clk(i), data=>rx_data(8*i+7 downto 8*i), last=>rx_last(i),write=>rx_write(i),rxerr=>rx_error(i),rate=>get_rate_word(1000),status=>(others=>'0'),tsof=>TSTAMP_DISABLED,tfreq=>TFREQ_DISABLED,reset_p=>rst);
 ti(i) <= (clk=>tx_clk(i),ready=>tx_ready(i),pstart=>'0',tnow=>TSTAMP_DISABLED,tfreq=>TFREQ_DISABLED,txerr=>'0',reset_p=>rst);
 tx_data(8*i+7 downto 8*i)<=to_mac(i).data;
 tx_valid(i)<=to_mac(i).valid; tx_last(i)<=to_mac(i).last;
 end generate;
 u: entity work.switch_core generic map(CORE_CLK_HZ=>125000000,PORT_COUNT=>N,DATAPATH_BYTES=>W,IBUF_KBYTES=>2,OBUF_KBYTES=>4,IBUF_PACKETS=>16,OBUF_PACKETS=>16,MAC_TABLE_SIZE=>64,SUPPORT_PAUSE=>false)
 port map(ports_rx_data=>ri,ports_tx_data=>to_mac,ports_tx_ctrl=>ti,err_ports=>open,err_switch=>open,errvec_t=>errors,cfg_ack=>open,log_txd=>open,scrub_req_t=>'0',core_clk=>clk,core_reset_p=>rst);
end;
