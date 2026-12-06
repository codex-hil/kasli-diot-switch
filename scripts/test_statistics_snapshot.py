#!/usr/bin/env python3
from ghdl_cached import r,run,flags
for f in [r/'rtl/cdc_snapshot.vhd',r/'adapters/satcat5/eth_statistics.vhd',r/'sim/statistics_snapshot_tb.vhd']:
 print(run(['-a',*flags,str(f)]),end='')
print(run(['-e',*flags,'-Werror=binding','statistics_snapshot_tb']),end='')
s=run(['-r',*flags,'statistics_snapshot_tb','--assert-level=error','--stop-time=10us','--ieee-asserts=disable-at-0']);print(s,end='')
assert 'All tests completed.' in s
print('PASS RX/TX/broadcast frame+byte snapshot across 3 unrelated clocks and exact interval clear')
