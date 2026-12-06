#!/usr/bin/env python3
"""Isolated prototype test; does not modify the qualified switch work library."""
from ghdl_cached import r, run
work = r / 'evidence/diagnostics-unit-work'
work.mkdir(exist_ok=True)
flags = ['--std=93c', '--workdir=' + str(work)]
for name in ['event_counters.vhd', 'event_counters_tb.vhd']:
    print(run(['-a', *flags, str(r / ('prototypes/diagnostics' if name.endswith('_tb.vhd') else 'rtl') / name)]), end='')
print(run(['-e', *flags, 'event_counters_tb']), end='')
result = run(['-r', *flags, 'event_counters_tb', '--assert-level=error', '--stop-time=20us'])
print(result, end='')
assert 'All tests completed.' in result
print('PASS: concurrent 64-bit event capture, >255 events, held snapshot, modulo rollover, asynchronous reset/recovery')

for name in ['diagnostic_snapshot.vhd', 'diagnostic_snapshot_tb.vhd']:
    print(run(['-a', *flags, str(r / ('prototypes/diagnostics' if name.endswith('_tb.vhd') else 'rtl') / name)]), end='')
print(run(['-e', *flags, 'diagnostic_snapshot_tb']), end='')
result = run(['-r', *flags, 'diagnostic_snapshot_tb', '--assert-level=error', '--stop-time=20us'])
print(result, end='')
assert 'All tests completed.' in result
print('PASS: snapshot handshake, coherent payload, generation, stopped source, busy requests, reset pending/recovery')

for name in ['diagnostic_event_bank.vhd', 'diagnostic_event_bank_tb.vhd']:
    print(run(['-a', *flags, str(r / ('prototypes/diagnostics' if name.endswith('_tb.vhd') else 'rtl') / name)]), end='')
print(run(['-e', *flags, 'diagnostic_event_bank_tb']), end='')
result = run(['-r', *flags, 'diagnostic_event_bank_tb', '--assert-level=error', '--stop-time=30us'])
print(result, end='')
assert 'All tests completed.' in result
print('PASS: integrated live counters/mailbox, monotonic fresh banks, exact final event conservation, stopped clock persistence, global reset')

for name in ['common_functions.vhd', 'common_primitives.vhd', 'cfgbus_common.vhd']:
    print(run(['-a', *flags, str(r / 'reference/satcat5/src/vhdl/common' / name)]), end='')
for name in ['diagnostic_cfgbus.vhd', 'diagnostic_cfgbus_tb.vhd']:
    print(run(['-a', *flags, str(r / ('prototypes/diagnostics' if name.endswith('_tb.vhd') else 'rtl') / name)]), end='')
print(run(['-e', *flags, 'diagnostic_cfgbus_tb']), end='')
result = run(['-r', *flags, 'diagnostic_cfgbus_tb', '--assert-level=error', '--stop-time=30us'])
print(result, end='')
assert 'All tests completed.' in result
print('PASS: CSR split 64-bit values, status/generation, byte enables, busy rejection/clear precedence, address isolation/error and reset')

print(run(['-a', *flags, str(r / 'rtl/register_interface.vhd')]), end='')
print(run(['-a', *flags, str(r / 'prototypes/diagnostics/diagnostic_wishbone_tb.vhd')]), end='')
print(run(['-e', *flags, 'diagnostic_wishbone_tb']), end='')
result = run(['-r', *flags, 'diagnostic_wishbone_tb', '--assert-level=error', '--stop-time=30us'])
print(result, end='')
assert 'All tests completed.' in result
print('PASS: real Wishbone/ConfigBus/counter/mailbox chain, exact event conservation, polling and split reads, stopped source, bus errors/timeouts, reset recovery')
