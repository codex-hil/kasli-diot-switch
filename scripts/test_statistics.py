#!/usr/bin/env python3
from ghdl_cached import r,run,flags
for f in [r/'sim/statistics_tb.vhd']:
 print(run(['-a',*flags,str(f)]),end='')
print(run(['-e',*flags,'-Werror=binding','statistics_tb']),end='')
s=run(['-r',*flags,'statistics_tb','--assert-level=error','--stop-time=800ns','--ieee-asserts=disable-at-0']);print(s,end='')
assert 'All tests completed.' in s
print('PASS statistics:independent RX/TX/status clocks,overflow and packet-error routing,snapshot and interval clear')
