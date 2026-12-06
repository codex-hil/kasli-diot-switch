#!/usr/bin/env python3
"""Whole switch ingress/forwarding/output overflow/device6 CSR conservation."""
from ghdl_cached import r,run,flags
print(run(['-a',*flags,str(r/'sim/switch_tx_overflow_system_tb.vhd')]),end='')
print(run(['-e',*flags,'switch_tx_overflow_system_tb']),end='')
result=run(['-r',*flags,'switch_tx_overflow_system_tb','--assert-level=error','--stop-time=400us'])
print(result,end='')
assert 'All tests completed.' in result
print('PASS whole-switch device6 TX overflow conservation and recovery')
