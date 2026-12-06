#!/usr/bin/env python3
from ghdl_cached import r,run,flags
for name in ['RAM32X1D','RAM64X1D','RAM128X1D']:
 print(run(['-m',*flags,'--work=unisim','--workdir='+str(r/'evidence/ghdl-llvm/unisim'),name]),end='')
for f in [r/'reference/satcat5/src/vhdl/xilinx/7series_mem.vhd',r/'sim/dpram_fast.vhd',r/'sim/dpram_model_tb.vhd']:
 print(run(['-a',*flags,str(f)]),end='')
print(run(['-e',*flags,'-Werror=binding','dpram_model_tb']),end='')
s=run(['-r',*flags,'dpram_model_tb','--assert-level=error','--stop-time=4300ns','--ieee-asserts=disable-at-0']);print(s,end='')
assert 'All tests completed.' in s
print('PASS word-wide functional SelectRAM model vs actual UNISIM:AW1..7,SIMTEST on/off,512 writes,independent clocks')
