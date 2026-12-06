#!/usr/bin/env python3
from ghdl_cached import r,run,flags
for f in [r/'adapters/satcat5/7series_sync.vhd',r/'adapters/satcat5/fifo_smol_async.vhd',r/'sim/cdc_fifo_tb.vhd']:
 print(run(['-a',*flags,str(f)]),end='')
print(run(['-e',*flags,'-Werror=binding','cdc_fifo_tb']),end='')
for depth in range(1,8):
 s=run(['-r',*flags,'cdc_fifo_tb','-gDEPTH_LOG2='+str(depth),'--assert-level=error','--stop-time=90us','--ieee-asserts=disable-at-0']);print(s,end='')
 assert 'All tests completed.' in s
 print('PASS CDC FIFO depth',2**depth,':unrelated clocks,backpressure,stopped clocks,reset,no loss/replay/corruption')
