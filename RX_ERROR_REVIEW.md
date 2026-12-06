# PHY RX_ER packet invalidation — 2026-10-20

Target:XC7A200TFFG1156-3,11 physical1000BASE-X ports plus CPU; SFP3 excluded.
Project version:prototype-v0.1-development, implementation revision RXER-v1.
No hardware access, programming, reset, UART/SPI/Ethernet test or flash write.

## Reproduced failure

The CDC-v3 prototype carried PHY receive errors through the diagnostic rxerr
path but did not include them in the packet FIFO's commit decision. A complete
frame whose bytes have valid FCS could therefore be forwarded despite RX_ER.
A minimum-size frame with an error on its first preamble byte escaped to the
CPU at5452ns. [Before-fix log](evidence/rx-error-before.log).

Golden test frames/FCS are generated independently with Python zlib. Bad-source
MAC80 frames differ from their following good frame in source and payload, so
forwarding the bad frame cannot substitute for a missing good frame and pass
an eventual-count-only check.

## Repair

1. ethernet_port latches error across the entire raw frame, including preamble,
   SFD and first idle/termination cycle. It clears on next raw frame or reset;
   isolated idle errors do not poison a later frame. Link-disable also clears it.
2. A separate RX-domain abort sideband accompanies the physical ingress through
   switch_system and the selected SatCat5 switch_core/switch_port_rx. The public
   switch_system physical/CPU/Wishbone interface is unchanged. The internal CPU
   abort bit is tied low; cpu_port retains its existing injection error handling.
3. The adapted eth_frame_check accepts an optional in_abort(default0), accumulates
   it on valid words until EOF, and uses the existing eth_frame_parcrc2 error
   sideband to preserve the actual single/parallel CRC pipeline latency.
4. The final integrity decision rejects any aborted frame independently of CRC.
   It reverts only that uncommitted packet; it does not reset the whole queue,
   alter CRC/data bits or truncate the stream. Good packets before/after remain
   eligible. An aborted valid-FCS packet is DROP_BADFRM, not DROP_BADFCS.

Recreate all adapters with scripts/make_satcat5_adapters.py. Its RX-error helper
preserves upstream copyright/license and generates reviewable complete diffs.
Named optional inputs preserve existing upstream callers, including disabled
portx paths. The existing diagnostic crossing remains separate from frame
integrity and is not used as a stretched per-frame acceptance flag.

The abort chain remains entirely within each ingress RX domain. Descriptor,
payload RAM, CPU and CSR clock-crossing protocols remain unchanged. Physical
constraints and CDC are nevertheless rechecked for the new implementation.

## Tests

The checker unit tests1,2,4,8,16,64-byte words,12 frame decisions each, including:
first/middle/final-word aborts, consecutive frames without idle bus cycles,
idle/write-gap errors, bad FCS,1518-byte frames, partial final words and reset
of an aborted incomplete frame. Every output byte is compared even on reverted
frames; the abort implementation must not modify data.
[Unit log](evidence/frame-abort-unit.log). Width64 needs the GHDL simulation
stack-object guard raised to1024KiB for an upstream CRC table; no assertion is
removed to accommodate it. This is generic unit coverage, not a64-byte-wide
physical datapath claim.

The full-switch regression drives independent RX/TX clocks, injects errors at
wire byte0(preamble),7(SFD),8(first header),40(payload),67(last payload),
68(first FCS),71(last FCS) and72(first termination/idle). Each bad frame is
followed by a good frame at minimum12-byte IFG and an unknown-destination probe:
the rejected source must not appear in the learning FDB. CPU and each physical
egress are byte/length checked. Also test an isolated idle error and reset while
RX_VALID remains asserted in an errored incomplete frame, then good recovery.
FLOOD_ONLY checks rejection/recovery; FDB absence in that mode is not learning proof.

Expected injected PHY errors make upstream SatCat5 emit the exact simulation
report 'Input interface error' at severity error. The dedicated runner continues
that report to observe the packet decision, retains severity-failure assertions,
and rejects every other severity-error report/assertion. It does not globally
ignore errors or turn a failed/incomplete run into PASS. The old reproduction
uses the same runner so it reaches the independently detected frame leak.

Reproduce with `make sim-rx-error` after the documented dependency and memory-model
setup. Full-switch tests use the validated fast functional SelectRAM model;
there is no analog metastability, GTP/CDR, module or external media simulation.
The independent-clock baseline regression is also rerun against the new HDL.

## Qualification boundary

New implementation labels are11-rxer-v1-learning-real and11-rxer-v1-flood-real.
Only their completed actual reports qualify changed HDL; CDC-v3's older positive
slack and utilization are retained as historical evidence. No extrapolated LUT,
FF or BRAM result is a measurement. Resource/timing/functional status is recorded
in the top-level reports and ACCEPTANCE_STATUS.json.

Physical board-safe top/startup, full counters, timed aging, real media tests and
actual four-core coimplementation remain separate requirements. This repair does
not establish overall product acceptance or authorize loading a benchmark top.

## Completed results

All5 final test groups pass:6 checker word widths,learning2+CPU,FLOOD_ONLY2+CPU,
learning11+CPU and the existing asynchronous directed2+CPU regression.
[Results](evidence/rxer-test-results.json), [source hashes](evidence/rxer-test-manifest.json).
Both new11+CPU implementations pass measured resource ceilings,internal setup/
hold,endpoint CDC review and physical bounds. Learning routes at28966LUT,
28850FF,24BRAM,WNS+.258/WHS+.061ns;flood26792/27191/24,+.472/+.049ns.
Clock use remains11GTP,22BUFG,7PLL,6MMCM;DSP0. The88 raw reviewed Critical CDC
findings remain per mode;no blanket waivers. Final I/O/startup/hardware and full
product acceptance remain open. [Qualification](evidence/rxer-qualification.json).
