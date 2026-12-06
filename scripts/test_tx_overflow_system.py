#!/usr/bin/env python3
"""Directed forwarding regression with optional TX bank off/on (not congestion proof)."""
from ghdl_cached import r, run, flags
print(run(['-a', *flags, str(r/'sim/switch_directed_tb.vhd')]), end='')
print(run(['-e', *flags, 'switch_directed_tb']), end='')
for enabled in ('false', 'true'):
    result = run(['-r', *flags, 'switch_directed_tb',
                  '-gTX_OVERFLOW_DIAGNOSTICS='+enabled,
                  '--assert-level=error', '--stop-time=500us'])
    print(result, end='')
    assert 'All tests completed.' in result, 'Missing completion: '+enabled
    print('PASS directed forwarding TX_OVERFLOW_DIAGNOSTICS='+enabled)
