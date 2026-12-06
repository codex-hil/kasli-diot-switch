-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.switch_types.all;
use work.cfgbus_common.all;
use work.common_primitives.all;
entity switch_system is
 generic(P:positive:=2;W:positive:=4;FLOOD_ONLY:boolean:=false;IBUF_KBYTES:positive:=2;
 DEFAULT_PORT_MASK:std_logic_vector:=x"FFFFFFFF";EXTENDED_RX_DIAGNOSTICS:boolean:=false;FIRST_FAULT_DIAGNOSTICS:boolean:=false;TX_OVERFLOW_DIAGNOSTICS:boolean:=false;TX_REJECT_DIAGNOSTICS:boolean:=false;TX_PROGRESS_DIAGNOSTICS:boolean:=false;TRACE_PORT:integer:=-1;RX_SPACING_DIAGNOSTICS:boolean:=false;LOCAL_ADMIN_RESET:boolean:=false;SHARED_ADMIN_PORTS:natural:=0);
 port(clk,rst:in std_logic;
 rx_clk,tx_clk:in std_logic_vector(P-1 downto 0);
 rx_enabled,tx_enabled:in std_logic_vector(P-1 downto 0);
 rx_data:in std_logic_vector(8*P-1 downto 0);
 rx_valid,rx_error:in std_logic_vector(P-1 downto 0);
 tx_data:out std_logic_vector(8*P-1 downto 0);
 tx_valid:out std_logic_vector(P-1 downto 0);tx_ready:in std_logic_vector(P-1 downto 0);
 cpu_rx_data:in std_logic_vector(7 downto 0);cpu_rx_valid,cpu_rx_last,cpu_rx_error:in std_logic;
 cpu_rx_ready:out std_logic;cpu_tx_data:out std_logic_vector(7 downto 0);
 cpu_tx_valid,cpu_tx_last:out std_logic;cpu_tx_ready:in std_logic;
 wb_cyc,wb_stb,wb_we:in std_logic;wb_adr:in std_logic_vector(17 downto 0);
 wb_dat_w:in std_logic_vector(31 downto 0);wb_sel:in std_logic_vector(3 downto 0);
 wb_dat_r:out std_logic_vector(31 downto 0);wb_ack,wb_err:out std_logic;
 tx_reset_observed:in std_logic_vector(P-1 downto 0):=(others=>'0');
 rx_reset_observed:in std_logic_vector(P-1 downto 0):=(others=>'0'));
end;
architecture rtl of switch_system is
 signal ri:array_rx_m2s(P downto 0);
 signal td:array_tx_s2m(P downto 0);
 signal tc:array_tx_m2s(P downto 0);
 signal ep:array_port_error(P downto 0);
 signal es:array_switch_error(0 downto 0);
 signal cmd:cfgbus_cmd;
 signal replies:cfgbus_ack_array(4*P+7 downto 0);
 signal fdb_hit_i,fdb_miss_i:std_logic;
 signal fdb_psrc_i:integer range 0 to P;
 constant RX_EVENT_COUNT:positive:=5+3*boolean'pos(EXTENDED_RX_DIAGNOSTICS);
 constant RX_DIAG_COUNT:positive:=RX_EVENT_COUNT+boolean'pos(FIRST_FAULT_DIAGNOSTICS);
 constant RX_META_WIDTH:natural:=64*boolean'pos(FIRST_FAULT_DIAGNOSTICS);
 constant RX_DIAG_STRIDE:positive:=16*(1+boolean'pos(EXTENDED_RX_DIAGNOSTICS));
 constant TX_EVENT_COUNT:positive:=(P+1)*(1+3*boolean'pos(TX_REJECT_DIAGNOSTICS));
 constant TX_META_WIDTH:natural:=64*(P+1)*boolean'pos(TX_REJECT_DIAGNOSTICS);
 constant TX_DIAG_COUNT:positive:=TX_EVENT_COUNT+(P+1)*boolean'pos(TX_REJECT_DIAGNOSTICS);
 signal trace_idx,trace_next:natural range 0 to 63:=0;signal trace_count:natural range 0 to 64;
 signal trace_valid,trace_wrapped,trace_expired,trace_uv,trace_reset:std_logic;
 signal trace_row,trace_unsafe:std_logic_vector(255 downto 0);
 signal rx_spacing:std_logic_vector(768*P-1 downto 0);
 signal tx_progress:std_logic_vector(512*P-1 downto 0);
 signal tx_causes:std_logic_vector(3*(P+1)-1 downto 0);
 signal tx_faults:std_logic_vector(64*(P+1)-1 downto 0);
 signal tx_overflow:std_logic_vector(P downto 0);
 signal rx_diag:std_logic_vector(5*(P+1)-1 downto 0);
 signal rx_causes:std_logic_vector(3*(P+1)-1 downto 0);
 signal rx_faults:std_logic_vector(64*(P+1)-1 downto 0);
 signal admin_cfg:cfgbus_word;
 signal rx_on,tx_on,admin_rx,admin_tx,link_rx_sys,link_tx_sys:std_logic_vector(P-1 downto 0);
 signal active:std_logic_vector(P downto 0);
 signal cpu_reset:std_logic;
 signal rx_abort:std_logic_vector(P downto 0):=(others=>'0');
 signal reply:cfgbus_ack;
 signal scrub:std_logic:='0';
 signal ticks:integer range 0 to 124999999:=0;
begin
 assert not TX_REJECT_DIAGNOSTICS or TX_OVERFLOW_DIAGNOSTICS report "TX rejection diagnostics require lifetime bank" severity failure;
 assert not FIRST_FAULT_DIAGNOSTICS or EXTENDED_RX_DIAGNOSTICS report "First-fault mode requires extended counters" severity failure;
 diagnostics:for n in 0 to P generate
  signal request,busy,valid,completed:std_logic;
  signal generation:std_logic_vector(31 downto 0);
  signal data:std_logic_vector(64*RX_DIAG_COUNT-1 downto 0);
  signal diag_input:std_logic_vector(RX_EVENT_COUNT-1 downto 0);
  signal metadata:std_logic_vector(RX_META_WIDTH-1 downto 0);
 begin
  legacy_diag:if not EXTENDED_RX_DIAGNOSTICS generate
   diag_input<=rx_diag(5*n+4 downto 5*n);
  end generate;
  extended_diag:if EXTENDED_RX_DIAGNOSTICS generate
   diag_input<=rx_causes(3*n+2 downto 3*n)&rx_diag(5*n+4 downto 5*n);
  end generate;
  first_fault:if FIRST_FAULT_DIAGNOSTICS generate
   metadata<=rx_faults(64*n+63 downto 64*n);
  end generate;
  no_metadata:if not FIRST_FAULT_DIAGNOSTICS generate metadata<=(others=>'0');end generate;
  bank:entity work.diagnostic_event_bank generic map(COUNT=>RX_EVENT_COUNT,META_WIDTH=>RX_META_WIDTH)
   port map(src_clk=>ri(n).clk,dst_clk=>cmd.clk,reset_p=>rst,
    events=>diag_input,request=>request,busy=>busy,valid=>valid,
    completed=>completed,generation=>generation,data=>data,metadata=>metadata);
  csr:entity work.diagnostic_cfgbus generic map(DEV_ADDR=>4,COUNT=>RX_DIAG_COUNT,BASE_ADDR=>RX_DIAG_STRIDE*n,WINDOW_WORDS=>RX_DIAG_STRIDE)
   port map(cfg_cmd=>cmd,cfg_ack=>replies(4+n),busy=>busy,valid=>valid,
    generation=>generation,data=>data,request=>request);
 end generate;
 fdb_diagnostics:for n in 0 to P generate
  signal events:std_logic_vector(1 downto 0);
  signal request,busy,valid,completed:std_logic;
  signal generation:std_logic_vector(31 downto 0);
  signal data:std_logic_vector(127 downto 0);
 begin
  events(0)<=fdb_hit_i when fdb_psrc_i=n else '0';
  events(1)<=fdb_miss_i when fdb_psrc_i=n else '0';
  bank:entity work.diagnostic_event_bank generic map(COUNT=>2)
   port map(src_clk=>clk,dst_clk=>cmd.clk,reset_p=>rst,events=>events,
    request=>request,busy=>busy,valid=>valid,completed=>completed,
    generation=>generation,data=>data);
  csr:entity work.diagnostic_cfgbus generic map(DEV_ADDR=>5,COUNT=>2,
   BASE_ADDR=>8*n,WINDOW_WORDS=>8,AVAILABLE=>not FLOOD_ONLY)
   port map(cfg_cmd=>cmd,cfg_ack=>replies(P+5+n),busy=>busy,valid=>valid,
    generation=>generation,data=>data,request=>request);
 end generate;
 -- One coherent bank covers physical ports and the CPU, in that order.
 tx_diagnostics:if TX_OVERFLOW_DIAGNOSTICS generate
  signal request,busy,valid,completed:std_logic;
  signal generation:std_logic_vector(31 downto 0);
  signal data:std_logic_vector(64*TX_DIAG_COUNT-1 downto 0);
  signal events:std_logic_vector(TX_EVENT_COUNT-1 downto 0);
  signal metadata:std_logic_vector(TX_META_WIDTH-1 downto 0);
 begin
  extended:if TX_REJECT_DIAGNOSTICS generate
   events<=tx_causes & tx_overflow;metadata<=tx_faults;
  end generate;
  legacy:if not TX_REJECT_DIAGNOSTICS generate
   events<=tx_overflow;metadata<=(others=>'0');
  end generate;
  bank:entity work.diagnostic_event_bank generic map(COUNT=>TX_EVENT_COUNT,META_WIDTH=>TX_META_WIDTH)
   port map(src_clk=>clk,dst_clk=>cmd.clk,reset_p=>rst,events=>events,
    request=>request,busy=>busy,valid=>valid,completed=>completed,
    generation=>generation,data=>data,metadata=>metadata);
  csr:entity work.diagnostic_cfgbus generic map(DEV_ADDR=>6,COUNT=>TX_DIAG_COUNT)
   port map(cfg_cmd=>cmd,cfg_ack=>replies(2*P+6),busy=>busy,valid=>valid,
    generation=>generation,data=>data,request=>request);
 end generate;
 no_tx_diagnostics:if not TX_OVERFLOW_DIAGNOSTICS generate
  replies(2*P+6)<=cfgbus_idle;
 end generate;
 admin:cfgbus_register_sync generic map(DEVADDR=>3,REGADDR=>0,
  RSTVAL=>std_logic_vector(resize(resize(unsigned(DEFAULT_PORT_MASK),P+1),32)),
  WR_MASK=>cfgbus_mask_lsb(P+1))
 port map(cfg_cmd=>cmd,cfg_ack=>replies(3),sync_clk=>clk,sync_val=>admin_cfg);
 linkrx:sync_buffer_slv generic map(IO_WIDTH=>P)
 port map(in_flag=>rx_enabled,out_flag=>link_rx_sys,out_clk=>clk,reset_p=>rst);
 linktx:sync_buffer_slv generic map(IO_WIDTH=>P)
 port map(in_flag=>tx_enabled,out_flag=>link_tx_sys,out_clk=>clk,reset_p=>rst);
 active(P-1 downto 0)<=link_rx_sys and link_tx_sys and admin_cfg(P-1 downto 0);
 rx_on<=rx_enabled and admin_rx;tx_on<=tx_enabled and admin_tx;
 active(P)<=admin_cfg(P);cpu_reset<=rst or not admin_cfg(P);
 rx_abort(P)<='0'; -- CPU adapter owns its injection error/FCS handling
 g:for i in 0 to P-1 generate
  signal admin_rx_reset,admin_tx_reset:std_logic;
  signal admin_tx_separate:std_logic;
 begin
  -- KD11 candidate: assertion remains asynchronous; release is owned by
  -- each destination clock before reaching the admin synchronizer CLR pins.
  local_admin_release:if LOCAL_ADMIN_RESET generate
   rx_release:sync_reset port map(in_reset_p=>rst,out_reset_p=>admin_rx_reset,out_clk=>rx_clk(i));
   tx_release:sync_reset port map(in_reset_p=>rst,out_reset_p=>admin_tx_reset,out_clk=>tx_clk(i));
  end generate;
  legacy_admin_release:if not LOCAL_ADMIN_RESET generate
   admin_rx_reset<=rst;admin_tx_reset<=rst;
  end generate;
  ar:sync_buffer port map(in_flag=>admin_cfg(i),out_flag=>admin_rx(i),out_clk=>rx_clk(i),reset_p=>admin_rx_reset);
  atx:sync_buffer port map(in_flag=>admin_cfg(i),out_flag=>admin_tx_separate,out_clk=>tx_clk(i),reset_p=>admin_tx_reset);
  -- Caller explicitly promises one shared RX/TX clock for these first ports.
  admin_tx(i)<=admin_rx(i) when i<SHARED_ADMIN_PORTS else admin_tx_separate;
  shared_clock_contract:if i<SHARED_ADMIN_PORTS generate
   -- synthesis translate_off
   assert rx_clk(i)=tx_clk(i) report "Shared admin clock contract violated" severity failure;
   -- synthesis translate_on
  end generate;
  u:entity work.ethernet_port generic map(TX_PROGRESS_DIAGNOSTICS=>TX_PROGRESS_DIAGNOSTICS,RX_SPACING_DIAGNOSTICS=>RX_SPACING_DIAGNOSTICS)
  port map(tx_clk=>tx_clk(i),rx_clk=>rx_clk(i),
   reset_p=>rst,rx_enabled=>rx_on(i),tx_enabled=>tx_on(i),
   rx_data=>rx_data(8*i+7 downto 8*i),rx_valid=>rx_valid(i),rx_error=>rx_error(i),
   tx_data=>tx_data(8*i+7 downto 8*i),tx_valid=>tx_valid(i),tx_ready=>tx_ready(i),
   rx_frame_abort=>rx_abort(i),prx=>ri(i),ptx=>td(i),pctrl=>tc(i),tx_link_observed=>tx_enabled(i),
   tx_progress_words=>tx_progress(512*i+511 downto 512*i),tx_reset_observed=>tx_reset_observed(i),rx_spacing_words=>rx_spacing(768*i+767 downto 768*i),rx_reset_observed=>rx_reset_observed(i));
  spacing_enabled:if RX_SPACING_DIAGNOSTICS generate
   bank:entity work.rx_spacing_cfgbank generic map(PORT_INDEX=>i)
    port map(src_clk=>rx_clk(i),reset_p=>rst,live_words=>rx_spacing(768*i+767 downto 768*i),cfg_cmd=>cmd,cfg_ack=>replies(3*P+8+i));
  end generate;
  spacing_disabled:if not RX_SPACING_DIAGNOSTICS generate replies(3*P+8+i)<=cfgbus_idle;end generate;
  progress_enabled:if TX_PROGRESS_DIAGNOSTICS generate
   bank:entity work.tx_progress_cfgbank generic map(PORT_INDEX=>i)
    port map(src_clk=>tx_clk(i),reset_p=>rst,live_words=>tx_progress(512*i+511 downto 512*i),cfg_cmd=>cmd,cfg_ack=>replies(2*P+7+i));
  end generate;
  progress_disabled:if not TX_PROGRESS_DIAGNOSTICS generate
   replies(2*P+7+i)<=cfgbus_idle;
  end generate;
 end generate;
 cpu:entity work.cpu_port port map(clk=>clk,rst=>cpu_reset,rx_data=>cpu_rx_data,
 rx_valid=>cpu_rx_valid,rx_last=>cpu_rx_last,rx_error=>cpu_rx_error,rx_ready=>cpu_rx_ready,
 tx_data=>cpu_tx_data,tx_valid=>cpu_tx_valid,tx_last=>cpu_tx_last,tx_ready=>cpu_tx_ready,
 prx=>ri(P),ptx=>td(P),pctrl=>tc(P));
 regs:entity work.register_interface port map(clk=>clk,rst=>rst,wb_cyc=>wb_cyc,
 wb_stb=>wb_stb,wb_we=>wb_we,wb_adr=>wb_adr,wb_dat_w=>wb_dat_w,wb_sel=>wb_sel,
 wb_dat_r=>wb_dat_r,wb_ack=>wb_ack,wb_err=>wb_err,cmd=>cmd,reply=>reply);
 assert TRACE_PORT>=-1 and TRACE_PORT<P report "switch_system trace physical port only" severity failure;
 trace_enabled:if TRACE_PORT>=0 generate
  bank:entity work.fifo_trace_cfgbank generic map(DEV_ADDR=>8,PORT_INDEX=>TRACE_PORT)
  port map(src_clk=>clk,source_reset=>trace_reset,trace_valid=>trace_valid,trace_wrapped=>trace_wrapped,trace_expired=>trace_expired,trace_count=>trace_count,trace_next=>trace_next,memory_index=>trace_idx,memory_data=>trace_row,cfg_cmd=>cmd,cfg_ack=>replies(3*P+7));
 end generate;
 trace_disabled:if TRACE_PORT=-1 generate replies(3*P+7)<=cfgbus_idle;end generate;
 reply<=cfgbus_merge(replies);
 core:entity work.switch_core generic map(DEV_ADDR=>0,CORE_CLK_HZ=>125000000,
 PORT_COUNT=>P+1,DATAPATH_BYTES=>W,FLOOD_ONLY=>FLOOD_ONLY,MAC_TABLE_EDIT=>not FLOOD_ONLY,IBUF_KBYTES=>IBUF_KBYTES,OBUF_KBYTES=>16,
 IBUF_PACKETS=>16,OBUF_PACKETS=>16,MAC_TABLE_SIZE=>64,SUPPORT_PAUSE=>false,
 SUPPORT_PTP=>false,SUPPORT_VLAN=>false,ALLOW_PRECOMMIT=>false,TRACE_PORT=>TRACE_PORT)
 port map(trace_read_index=>trace_idx,trace_read_data=>trace_row,trace_valid=>trace_valid,trace_wrapped=>trace_wrapped,trace_expired=>trace_expired,trace_unsafe_valid=>trace_uv,trace_count=>trace_count,trace_next_index=>trace_next,trace_first_unsafe=>trace_unsafe,trace_source_reset=>trace_reset,forward_en=>active,ports_rx_data=>ri,ports_rx_abort=>rx_abort,ports_tx_data=>td,ports_tx_ctrl=>tc,
 fdb_hit=>fdb_hit_i,fdb_miss=>fdb_miss_i,fdb_psrc=>fdb_psrc_i,rx_diag_events=>rx_diag,rx_reject_causes=>rx_causes,rx_first_faults=>rx_faults,tx_overflow_events=>tx_overflow,tx_low_reject_causes=>tx_causes,tx_low_first_faults=>tx_faults,err_ports=>ep,err_switch=>es(0),errvec_t=>open,cfg_cmd=>cmd,cfg_ack=>replies(0),
 log_txd=>open,scrub_req_t=>scrub,core_clk=>clk,core_reset_p=>rst);
 stats:entity work.cfgbus_port_stats generic map(PORT_COUNT=>P+1,CFG_DEVADDR=>1)
 port map(rx_data=>ri,tx_data=>td,tx_ctrl=>tc,err_ports=>ep,cfg_cmd=>cmd,cfg_ack=>replies(1));
 swstats:entity work.cfgbus_switch_stats generic map(DEV_ADDR=>2,COUNT_WIDTH=>32)
 port map(err_switch=>es,cfg_cmd=>cmd,cfg_ack=>replies(2));
 process(clk) begin if rising_edge(clk) then
 if rst='1' then ticks<=0;scrub<='0';
 elsif ticks=124999999 then ticks<=0;scrub<=not scrub;
 else ticks<=ticks+1;end if;end if;end process;
end;
