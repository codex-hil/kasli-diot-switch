#!/usr/bin/env python3
"""Exercise the actual adapted packet FIFO in the prepared fast simulation library."""
from ghdl_cached import r, run, flags
flags = [s.replace('ghdl-llvm/', 'ghdl-llvm-fast/') for s in flags]
for name in ['event_counters.vhd', 'diagnostic_fifo_tb.vhd']:
    print(run(['-a', *flags, str(r / ('rtl' if name=='event_counters.vhd' else 'prototypes/diagnostics') / name)]), end='')
print(run(['-e', *flags, '-Werror=binding', 'diagnostic_fifo_tb']), end='')
result = run(['-r', *flags, 'diagnostic_fifo_tb', '--assert-level=error', '--stop-time=20us'])
print(result, end='')
assert 'All tests completed.' in result
assert 'Conservation PASS:' in result
