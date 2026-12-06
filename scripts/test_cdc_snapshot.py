#!/usr/bin/env python3
from ghdl_cached import r,run,flags
for f in [r/'adapters/satcat5/7series_sync.vhd',r/'rtl/cdc_snapshot.vhd',r/'sim/cdc_snapshot_tb.vhd']:
 print(run(['-a',*flags,str(f)]),end='')
print(run(['-e',*flags,'-Werror=binding','cdc_snapshot_tb']),end='')
s=run(['-r',*flags,'cdc_snapshot_tb','--assert-level=error','--stop-time=60us','--ieee-asserts=disable-at-0']);print(s,end='')
assert 'All tests completed.' in s
print('PASS coherent snapshot mailbox:unrelated clocks,continuous updates,stopped source/destination,reset,no torn word/replay')
