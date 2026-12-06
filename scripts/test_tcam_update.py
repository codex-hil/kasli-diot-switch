#!/usr/bin/env python3
from ghdl_cached import r,run,flags
print(run(['-a',*flags,str(r/'sim/tcam_update_tb.vhd')]),end='')
print(run(['-m',*flags,'-Werror=binding','tcam_update_tb']),end='')
s=run(['-r',*flags,'tcam_update_tb','--assert-level=error','--stop-time=10us','--ieee-asserts=disable-at-0']);print(s,end='')
assert 'All tests completed.' in s
print('PASS TCAM:initial learning,duplicate-key result update,other-key preservation,next-key insertion')
