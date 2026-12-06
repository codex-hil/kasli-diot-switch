#!/usr/bin/env python3
from ghdl_cached import r,run,flags
for f in [r/'adapters/satcat5/fifo_packet.vhd',r/'sim/cdc_watchdog_tb.vhd']:
 print(run(['-a',*flags,str(f)]),end='')
print(run(['-e',*flags,'-Werror=binding','cdc_watchdog_tb']),end='')
s=run(['-r',*flags,'cdc_watchdog_tb','--assert-level=error','--ieee-asserts=disable-at-0','--stop-time=5us']);print(s,end='')
assert 'All tests completed.' in s
print('PASS packet FIFO watchdog:unrelated clocks,stopped RX,stale flush,local reset release,exact packet recovery')
