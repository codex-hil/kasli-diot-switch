#!/usr/bin/env python3
from ghdl_cached import r,run,flags
# Use the already prepared accelerated library; this unit instantiates no RAM.
flags=[s.replace('ghdl-llvm/','ghdl-llvm-fast/') for s in flags]
for f in [r/'sim/frame_abort_tb.vhd']:
 print(run(['-a',*flags,str(f)]),end='')
print(run(['-e',*flags,'-Werror=binding','frame_abort_tb']),end='')
for width in [1,2,4,8,16,64]:
 s=run(['-r',*flags,'frame_abort_tb','-gW='+str(width),'--assert-level=error','--max-stack-alloc=1024','--stop-time=100us','--ieee-asserts=disable-at-0']);print(s,end='')
 assert 'All tests completed.' in s
 print('PASS frame abort:width',width,'first/middle/last error,back-to-back recovery,idle/gap errors,CRC,partial final word,reset')
