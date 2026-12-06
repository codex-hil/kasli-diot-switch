# RX spacing: integration plan and remaining qualification

2026-10-25: standalone monitor and unit tests now exist, with component synthesis
only. See [RX_SPACING_MONITOR.md](RX_SPACING_MONITOR.md). Optional DEV9 integration and timeout tests now pass (RX_SPACING_CSR.md). Physical
platform/UART and hardware qualification remain pending; no deployed monitor or new physical result.

Purpose: distinguish source-side short groups from accumulation after ingress.
Current KD08 captures output-queue input events. Those timestamps establish queue
arrival order but do not establish spacing of individual frames arriving from a
NIC. Aggregate pktgen elapsed time cannot supply the missing observation.

A possible next passive monitor should observe raw GMII RX in each port's local
125MHz recovered-clock domain. It must never drive the stream, reset or link.
Count frame length, accumulated raw_error, start/end and a local64-bit interval timer.
For the current1514-byte payload tests, identify raw frames of1526 bytes including
preamble/SFD/FCS. Label these "MTU-shaped raw frames": length plus no raw error
does not itself establish CRC validity or identify the test MAC. Existing CRC/
ingress counters and packet counts remain necessary context.

Measure EOF-to-EOF intervals only between consecutive matching frames. Any
intervening frame, link-down, observed port reset or administrative disable
invalidates the pairing; it must not erase lifetime counters. This avoids mixing
elapsed time across loss of clock/link or treating a short background packet as
a1514-byte test packet. Record pairing-invalidations separately.

Candidate cumulative counters: matching frames, valid interval pairs, intervals
below2000/3125/5000/6250 local cycles, raw-error frames, invalidations. Thresholds
are compile-time diagnostics at125MHz, not universal Ethernet conformance limits.
Only matching full-size frame pairs can be compared to the1538-cycle ideal minimum.
Short intervals can reflect multiple sources/traffic classes at a physical port;
absence of raw errors is not a valid-FCS verdict. Port-local ticks are not an
absolute common timestamp or a way to align unrelated recovered clock domains.

Expose lifetime64-bit totals and a contextual minimum through an existing coherent
snapshot mailbox. Analyze counter deltas inside the same before/after epoch;
a lifetime minimum predating the trial cannot be attributed to that trial.
Global reset clears history; observed reset/link loss invalidates the interval
pair only. No counter pulses may cross domains without a mailbox. Preserve
asynchronous-assert/synchronous-release reset discipline and stopped-clock timeout.
DEV9 is now assigned by RX_SPACING_CSR.md. No new UART version or deployed
bitstream is assigned by this plan.

Before hardware use: unit-test length/EOF boundaries, filtering, unrelated frames,
raw errors, link/reset/disable, rollover, snapshot consistency and clock stop;
verify independent source intervals in the full-switch synthetic benches; then
perform synthesis/implementation and CDC/physical timing review of the complete
candidate. Keep KD08 as the current retained image until qualification completes.

A finite hardware trial would need the shared EKF+DIOT leases, fresh source proofs,
unchanged offered count/rate/background/ACK limits and all raw observations. Stop
on the first failure and retain both RX interval counters and output-queue trace.
A short-gap delta during a trial supports source burst occurrence; it alone does
not prove a particular lost packet was caused by that burst. If source-side
spacing remains regular while output grouping grows, investigate the intervening
pipeline rather than declaring the NIC at fault. This document records remaining integration requirements. The linked module
contract describes the standalone implementation and its tests; no deployment
is reported. Later execution uses existing session authorization and shared
hardware leases.

2026-10-25 reset-domain review update: original direct pairing-reset→retained
counter CE dependency was replaced by synchronized guard/event staging. Current
unit/integration tests and paired logical synthesis are in rx-spacing-unit-v4,
rx-spacing-integration-v4 and rx-spacing-logic-synth-v2 evidence. Physical platform
reset taps/UART/implementation are still pending; no hardware image change.
