#!/usr/bin/env python3
"""Real fifo_priority overflow pulses -> lifetime mailbox -> device-6 CSR."""
from ghdl_cached import r,run,flags
print(run(['-a',*flags,str(r/'sim/tx_fifo_overflow_counter_tb.vhd')]),end='')
print(run(['-e',*flags,'tx_fifo_overflow_counter_tb']),end='')
result=run(['-r',*flags,'tx_fifo_overflow_counter_tb','--assert-level=error','--stop-time=40us'])
print(result,end='')
assert 'All tests completed.' in result
print('PASS real FIFO overflow pulse conservation, held lifetime CSR, exact payload/packet accounting, drain and recovery')
