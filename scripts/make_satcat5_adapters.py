#!/usr/bin/env python3
"""Recreate reviewable SatCat5 source adaptations from pinned upstream."""
from pathlib import Path
import difflib
r=Path(__file__).resolve().parents[1]
for name in ['switch_core','eth_statistics','mac_core','switch_port_rx','tcam_table','tcam_core']:
 src=r/'reference/satcat5/src/vhdl/common'/(name+'.vhd');s=src.read_text();t=s
 if name=='switch_core':
  t=t.replace('rx_clk          => pktin_clk(n),','rx_clk          => ports_rx_data(n).clk,')
  t=t.replace('    MAC_TABLE_EDIT  : boolean := true;', '''    FLOOD_ONLY      : boolean := false; -- Eliminate FDB hardware
    MAC_TABLE_EDIT  : boolean := true;''')
  t=t.replace('    -- Switch ports (0-1 Gbps)', '''    forward_en      : in std_logic_vector(PORT_COUNT+PORTX_COUNT-1 downto 0) := (others=>'1');
    -- Switch ports (0-1 Gbps)''')
  t=t.replace('    MAC_TABLE_EDIT  => MAC_TABLE_EDIT,','    MAC_TABLE_EDIT  => MAC_TABLE_EDIT,\n    FLOOD_ONLY      => FLOOD_ONLY,')
  t=t.replace('    in_psrc         => sched_select,','    forward_en      => forward_en,\n    in_psrc         => sched_select,')
  t=t.replace('        STRIP_FCS       => STRIP_FCS,','        STRIP_FCS       => STRIP_FCS,\n        ALLOW_MCTRL     => FLOOD_ONLY,')
  t=t.replace('gen_input : for n in PORT_COUNT-1 downto 0 generate', '''gen_input : for n in PORT_COUNT-1 downto 0 generate
    signal rx_macerr_q : std_logic := '0';
begin
    -- Register the preamble block's error-level expression in its own domain.
    process(ports_rx_data(n).clk) begin
        if rising_edge(ports_rx_data(n).clk) then
            rx_macerr_q <= ports_rx_data(n).rxerr;
        end if;
    end process;''')
  t=t.replace('rx_macerr       => ports_rx_data(n).rxerr,','rx_macerr       => rx_macerr_q,')
  patch='clock_delta.patch'
 elif name=='eth_statistics':
  old='u_pkt_err : sync_toggle2pulse\n    port map(\n    in_toggle   => err_port.mii_err,';assert s.count(old)==1
  t=t.replace(old,old.replace('err_port.mii_err','err_port.pkt_err'))
  a=t.index('p_errct :');t=t[:a]+t[a:].replace('stats_req_tx','stats_req_st');patch='statistics.patch'
  marker='signal status_async     : cfgbus_word;'
  t=t.replace(marker,marker+'''
signal rx_bundle,rx_snapshot : std_logic_vector(4*COUNT_WIDTH+TFREQ_WIDTH-1 downto 0);
signal tx_bundle,tx_snapshot : std_logic_vector(2*COUNT_WIDTH+TFREQ_WIDTH-1 downto 0);
signal safe_rx_freq,safe_tx_freq : tfreq_t;
''')
  for n in ['bcst_bytes','bcst_frames','rcvd_bytes','rcvd_frames','sent_bytes','sent_frames']:
   import re
   t=re.sub(r'^'+n+r'\s*<= lat_'+n+r';\n','',t,flags=re.M)
  marker='-- Receive clock domain.'
  new='''-- Bundled snapshots cross through a closed-loop mailbox; CSR logic only
-- reads destination-domain registers. No direct async snapshot-to-CSR path.
rx_bundle <= std_logic_vector(lat_bcst_bytes & lat_bcst_frames & lat_rcvd_bytes & lat_rcvd_frames & unsigned(lat_rx_freq));
tx_bundle <= std_logic_vector(lat_sent_bytes & lat_sent_frames & unsigned(lat_tx_freq));
u_snapshot_rx:entity work.cdc_snapshot generic map(WIDTH=>rx_bundle'length)
 port map(src_clk=>rx_clk,dst_clk=>status_clk,reset_p=>rx_reset_p,
 src_update=>stats_req_rx,src_data=>rx_bundle,dst_data=>rx_snapshot);
u_snapshot_tx:entity work.cdc_snapshot generic map(WIDTH=>tx_bundle'length)
 port map(src_clk=>tx_clk,dst_clk=>status_clk,reset_p=>tx_reset_p,
 src_update=>stats_req_tx,src_data=>tx_bundle,dst_data=>tx_snapshot);
bcst_bytes <= unsigned(rx_snapshot(4*COUNT_WIDTH+TFREQ_WIDTH-1 downto 3*COUNT_WIDTH+TFREQ_WIDTH));
bcst_frames <= unsigned(rx_snapshot(3*COUNT_WIDTH+TFREQ_WIDTH-1 downto 2*COUNT_WIDTH+TFREQ_WIDTH));
rcvd_bytes <= unsigned(rx_snapshot(2*COUNT_WIDTH+TFREQ_WIDTH-1 downto COUNT_WIDTH+TFREQ_WIDTH));
rcvd_frames <= unsigned(rx_snapshot(COUNT_WIDTH+TFREQ_WIDTH-1 downto TFREQ_WIDTH));
safe_rx_freq <= signed(rx_snapshot(TFREQ_WIDTH-1 downto 0));
sent_bytes <= unsigned(tx_snapshot(2*COUNT_WIDTH+TFREQ_WIDTH-1 downto COUNT_WIDTH+TFREQ_WIDTH));
sent_frames <= unsigned(tx_snapshot(COUNT_WIDTH+TFREQ_WIDTH-1 downto TFREQ_WIDTH));
safe_tx_freq <= signed(tx_snapshot(TFREQ_WIDTH-1 downto 0));

'''
  t=t.replace(marker,new+marker,1).replace('delta_freq <= lat_tx_freq - lat_rx_freq;','delta_freq <= safe_tx_freq - safe_rx_freq;')

 elif name=='mac_core':
  t=t.replace('    MAC_TABLE_EDIT  : boolean;', '''    FLOOD_ONLY      : boolean := false; -- Eliminate FDB hardware
    MAC_TABLE_EDIT  : boolean;''')
  t=t.replace('    -- Main input', '''    forward_en      : in std_logic_vector(PORT_COUNT-1 downto 0) := (others=>'1');
    -- Main input''',1)
  t=t.replace('signal lookup_mask', '''signal enable_mask : port_mask;
signal enable_valid : std_logic;
signal mask_write : std_logic;
signal table_report : cfgbus_word;
signal lookup_mask''',1)
  t=t.replace('and vport_mask and vrate_mask;', 'and vport_mask and vrate_mask and enable_mask;')
  t=t.replace('and lookup_valid and igmp_valid','and enable_valid and lookup_valid and igmp_valid')
  a=t.index('-- MAC-address lookup\nu_lookup');b=t.index('-- IGMP snooping',a)
  original=t[a:b]
  flood='''mask_write <= buf_write and bool2bit(buf_wcount=0);
table_report <= i2s(MAC_TABLE_SIZE,CFGBUS_WORD_SIZE) when not FLOOD_ONLY else x"00000000";

-- Freeze the administrative/link mask for the whole packet.
u_enable_fifo : entity work.fifo_smol_sync
    generic map(IO_WIDTH=>PORT_COUNT)
    port map(in_data=>forward_en,in_write=>mask_write,
             out_data=>enable_mask,out_valid=>enable_valid,out_read=>packet_done,
             clk=>clk,reset_p=>reset_p);
gen_learning : if not FLOOD_ONLY generate
'''+original+'''end generate;
gen_flood : if FLOOD_ONLY generate
    signal mask : port_mask;
begin
    ports : for n in 0 to PORT_COUNT-1 generate
        mask(n) <= bool2bit(n /= buf_psrc);
    end generate;
    u_mask : entity work.fifo_smol_sync
        generic map(IO_WIDTH=>PORT_COUNT)
        port map(in_data=>mask,in_write=>mask_write,
                 out_data=>lookup_mask,out_valid=>lookup_valid,out_read=>packet_done,
                 clk=>clk,reset_p=>reset_p);
    error_change<='0';error_table<='0';
    tbl_rd_ready<='0';tbl_rd_addr<=(others=>'0');tbl_rd_psrc<=0;tbl_wr_ready<='0';
end generate;

'''
  t=t[:a]+flood+t[b:]
  t=t.replace('reg_val     => i2s(MAC_TABLE_SIZE, CFGBUS_WORD_SIZE));','reg_val     => table_report);')
  patch='flood_mask.patch'
 elif name=='switch_port_rx':
  t=t.replace('    ALLOW_JUMBO     : boolean;', '    ALLOW_MCTRL     : boolean := false; -- Flood mode accepts valid MAC control\n    ALLOW_JUMBO     : boolean;')
  t=t.replace('    ALLOW_JUMBO => ALLOW_JUMBO,','    ALLOW_JUMBO => ALLOW_JUMBO,\n    ALLOW_MCTRL => ALLOW_MCTRL,')
  patch='control_frames.patch'
 elif name=='tcam_table':
  t=t.replace('signal cfg_ready_i  : std_logic;', 'signal cfg_ready_i  : std_logic;\nsignal cfg_reject_i : std_logic;')
  t=t.replace('    cfg_ready   => cfg_ready_i,', '    cfg_ready   => cfg_ready_i,\n    cfg_reject  => cfg_reject_i,')
  t=t.replace('cfg_ivec    <= to_unsigned(cfg_index, TIDX_WIDTH);', '''-- A duplicate leaves the CAM key intact, but updates its existing payload.
cfg_ivec    <= to_unsigned(tcam_tidx, TIDX_WIDTH) when cfg_reject_i='1'
          else to_unsigned(cfg_index, TIDX_WIDTH);''')
  patch='tcam_duplicate_update.patch'
 else:
  old="elsif (cfg_valid = '1') then\n            prerd_type := TCAM_SEARCH_CTRL;"
  assert t.count(old)==1
  t=t.replace(old,"elsif (match_start = '1') then\n            prerd_type := TCAM_SEARCH_CTRL;")
  patch='tcam_control_query.patch'
 assert t!=s
 out=r/'adapters/satcat5'/(name+'.vhd');out.write_text(t)
 (out.parent/patch).write_text(''.join(difflib.unified_diff(s.splitlines(True),t.splitlines(True),fromfile='upstream/'+src.name,tofile='adapted/'+src.name)))

# Recreate the three CDC primitives as part of the same reproducible adapter set.
import runpy
runpy.run_path(str(r/"scripts/make_cdc_adapters.py"), run_name="__main__")

# Explicit PHY frame integrity uses the CRC engine's matched error sideband.
runpy.run_path(str(r/"scripts/make_rx_error_adapters.py"), run_name="__main__")

# Native FDB destination-query events, independent of management table scans.
runpy.run_path(str(r/"scripts/make_fdb_adapters.py"), run_name="__main__")
