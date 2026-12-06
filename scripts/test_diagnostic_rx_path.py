#!/usr/bin/env python3
"""Drive the real checker+RX FIFO and verify exported source-domain events."""
from ghdl_cached import r, run, flags
flags = [s.replace('ghdl-llvm/', 'ghdl-llvm-fast/') for s in flags]
s = (r / 'sim/frame_abort_tb.vhd').read_text().replace('frame_abort_tb', 'diagnostic_rx_path_tb')
s = s.replace('use work.eth_frame_common.all;', 'use work.eth_frame_common.all;use work.cfgbus_common.all;')
s = s.replace(' signal result:frm_result_t;', ' signal events:std_logic_vector(4 downto 0);signal totals:std_logic_vector(319 downto 0);\n signal result:frm_result_t;')
a = s.index(' u:entity work.eth_frame_check')
b = s.index(' process\n procedure tick', a)
s = s[:a] + '''
 u:entity work.switch_port_rx
 generic map(DEV_ADDR=>0,CORE_CLK_HZ=>125000000,PORT_COUNT=>2,PORT_INDEX=>0,
 PTP_DOPPLER=>false,STRIP_FCS=>false,SUPPORT_LOG=>false,SUPPORT_PAUSE=>false,
 SUPPORT_PTP=>false,SUPPORT_VLAN=>false,ALLOW_JUMBO=>false,ALLOW_RUNT=>false,
 INPUT_BYTES=>W,OUTPUT_BYTES=>W,IBUF_KBYTES=>2,IBUF_PACKETS=>16)
 port map(rx_clk=>clk,rx_data=>di,rx_nlast=>il,rx_write=>iw,rx_abort=>ia,
 rx_macerr=>'0',rx_rate=>(others=>'0'),rx_tsof=>(others=>'0'),rx_tfreq=>(others=>'0'),rx_reset_p=>rst,
 out_data=>dout,out_meta=>open,out_nlast=>ol,out_last=>open,out_valid=>ow,out_ready=>'1',
 pause_tx=>open,diag_events=>events,err_badfrm=>open,err_rxmac=>open,err_overflow=>open,
 err_log_data=>open,err_log_write=>open,cfg_cmd=>CFGBUS_CMD_NULL,cfg_ack=>open,core_clk=>clk,core_reset_p=>rst);
 counters:entity work.event_counters generic map(5,64) port map(clk,rst,events,'0',open,totals);
 process(clk) begin if rising_edge(clk) then
 if rst='1' then received<=0;
 elsif ow='1' and ol>0 then received<=received+1;end if;end if;end process;
''' + s[b:]
s = s.replace("rst<='0';ia<='0';tick;", "rst<='0';ia<='0';tick;wait for 600 ns;")
s = s.replace('for i in 0 to 39 loop tick;end loop;', 'for i in 0 to 199 loop tick;end loop;')
s = s.replace('assert received=12', 'assert received=6')
s = s.replace(' report "All tests completed.";wait;', '''
 assert unsigned(totals(63 downto 0))=12 report "RX EOF tap" severity failure;
 assert unsigned(totals(127 downto 64))=6 report "RX PHY tap" severity failure;
 assert unsigned(totals(191 downto 128))=1 report "RX CRC tap" severity failure;
 assert unsigned(totals(255 downto 192))=6 report "RX final revert tap" severity failure;
 assert unsigned(totals(319 downto 256))=0 report "unexpected RX overflow" severity failure;
 report "All tests completed.";wait;
''')
out = r / 'build/diagnostics/diagnostic_rx_path_tb.vhd'
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(s)
for f in [r / 'rtl/event_counters.vhd', out]:
    print(run(['-a', *flags, str(f)]), end='')
print(run(['-e', *flags, '-Werror=binding', 'diagnostic_rx_path_tb']), end='')
for width in [1, 4, 16]:
    result = run(['-r', *flags, 'diagnostic_rx_path_tb', '-gW='+str(width), '--assert-level=error', '--stop-time=100us', '--ieee-asserts=disable-at-0'])
    print(result, end='')
    assert 'All tests completed.' in result
    print('PASS real RX path events width', width, 'EOF12 PHY6 CRC1 revert6 overflow0 output6')
