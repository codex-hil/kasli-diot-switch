#!/usr/bin/env python3
"""Attach native checker decisions to wide counters using the scored abort fixture.

Frame6 has both PHY abort and corrupted FCS. All output data and each frame's
reason are checked by the original fixture before cumulative counters are read.
"""
from ghdl_cached import r, run, flags
flags = [s.replace('ghdl-llvm/', 'ghdl-llvm-fast/') for s in flags]
s = (r / 'sim/frame_abort_tb.vhd').read_text()
s = s.replace('frame_abort_tb', 'diagnostic_checker_tb')
needle = " signal result:frm_result_t;signal received:natural:=0;"
assert s.count(needle) == 1
s = s.replace(needle, needle + '''
 signal events:std_logic_vector(6 downto 0);
 signal totals:std_logic_vector(447 downto 0);
 signal dv,dp,dc:std_logic;
''')
needle = " clk<=not clk after 4 ns;"
assert s.count(needle) == 1
s = s.replace(needle, needle + '''
 events(0)<=ow and result.commit;
 events(1)<=ow and result.revert;
 events(2)<=ow and result.revert when result.reason=DROP_BADFCS else '0';
 events(3)<=ow and result.revert when result.reason=DROP_BADFRM else '0';
 events(4)<=dv and dp;
 events(5)<=dv and dc;
 events(6)<=dv;
 counters:entity work.event_counters generic map(7,64)
  port map(clk,rst,events,'0',open,totals);
''')
needle = ' report "All tests completed.";wait;'
assert s.count(needle) == 1
s = s.replace(needle, '''
 assert unsigned(totals(63 downto 0))=6 report "accepted count" severity failure;
 assert unsigned(totals(127 downto 64))=6 report "double-counted or missing rejected frame" severity failure;
 assert unsigned(totals(191 downto 128))=1 report "CRC cause counter" severity failure;
 assert unsigned(totals(255 downto 192))=5 report "non-CRC integrity classification" severity failure;
 assert unsigned(totals(447 downto 384))=12 report "diagnostic decision strobe count" severity failure;
 assert unsigned(totals(319 downto 256))=6 report "independent PHY count" severity failure;
 assert unsigned(totals(383 downto 320))=1 report "independent CRC count" severity failure;
 assert unsigned(totals(63 downto 0))+unsigned(totals(127 downto 64))=12
  report "checker frame conservation" severity failure;
 report "Conservation PASS:12 checked=6 accepted+6 rejected;1 CRC including PHY+CRC frame,5 other integrity";
''' + needle)
s = s.replace('out_result=>result,clk=>clk', 'out_result=>result,diag_valid=>dv,diag_phy=>dp,diag_crc=>dc,clk=>clk')
out = r / 'build/diagnostics'
out.mkdir(parents=True, exist_ok=True)
fixture = out / 'diagnostic_checker_tb.vhd'
fixture.write_text(s)
for source in [r / 'rtl/event_counters.vhd', fixture]:
    print(run(['-a', *flags, str(source)]), end='')
print(run(['-e', *flags, '-Werror=binding', 'diagnostic_checker_tb']), end='')
for width in [1, 2, 4, 8, 16, 64]:
    result = run(['-r', *flags, 'diagnostic_checker_tb', '-gW=' + str(width),
                  '--assert-level=error', '--max-stack-alloc=1024', '--stop-time=100us',
                  '--ieee-asserts=disable-at-0'])
    print(result, end='')
    assert 'All tests completed.' in result and 'Conservation PASS:' in result
    print('PASS native checker counters width', width)
