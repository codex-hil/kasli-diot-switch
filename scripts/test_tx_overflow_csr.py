#!/usr/bin/env python3
"""Synthetic core-event/CDC/device-6 CSR test; not a real output-FIFO test."""
from ghdl_cached import r, run
work=r/'evidence/tx-overflow-csr-unit-work'
work.mkdir(exist_ok=True)
flags=['--std=93c','--workdir='+str(work)]
files=[r/'reference/satcat5/src/vhdl/common'/n for n in ('common_functions.vhd','common_primitives.vhd','cfgbus_common.vhd')]
files += [r/'rtl'/n for n in ('event_counters.vhd','diagnostic_snapshot.vhd','diagnostic_event_bank.vhd','diagnostic_cfgbus.vhd')]
files += [r/'prototypes/diagnostics/tx_overflow_csr_tb.vhd']
for p in files: print(run(['-a',*flags,str(p)]),end='')
print(run(['-e',*flags,'tx_overflow_csr_tb']),end='')
result=run(['-r',*flags,'tx_overflow_csr_tb','--assert-level=error','--stop-time=30us'])
print(result,end='')
assert 'All tests completed.' in result
print('PASS synthetic TX event/CDC/device-6 CSR: four ports, consecutive events, >255, held snapshots, non-consuming reads, generation, reset, device isolation')
