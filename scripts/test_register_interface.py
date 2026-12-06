#!/usr/bin/env python3
from ghdl_cached import r,run,flags
for f in [r/'rtl/register_interface.vhd',r/'scripts/register_interface_tb.vhd']:
 print(run(['-a',*flags,str(f)]),end='')
print(run(['-e',*flags,'register_interface_tb']),end='')
s=run(['-r',*flags,'register_interface_tb','--assert-level=error','--stop-time=2us']);print(s,end='')
assert 'All tests completed.' in s
print('PASS: single write/read commands, coherent reply, unmapped-read timeout, reset during read')
