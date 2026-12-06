#!/usr/bin/env python3
from ghdl_cached import r,run,flags
for f in [r/'adapters/satcat5/7series_sync.vhd',r/'sim/cdc_reset_tb.vhd']:
 print(run(['-a',*flags,str(f)]),end='')
print(run(['-e',*flags,'-Werror=binding','cdc_reset_tb']),end='')
for hold in [0,7]:
 s=run(['-r',*flags,'cdc_reset_tb','-gHOLD_MIN='+str(hold),'--assert-level=error','--stop-time=3us']);print(s,end='')
 assert 'All tests completed.' in s
 print('PASS asynchronous reset assertion,short gaps,local synchronous release,stopped clock,HOLD_MIN',hold)
