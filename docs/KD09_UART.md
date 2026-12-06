# KD09 optional RX spacing telemetry — offline prototype

Explicit version9; length1371bytes; little endian multi-byte fields; UART8N1.
Bytes0..1057 retain the KD08 body layout except byte2 is9. The old KD08 checksum
is removed. Append3banks of104bytes at1058+104*p (physical ports0..2):

| Relative offset | Content |
|---|---|
|0|valid bit7; error bits0..2 (0 none,1 bus,2 reader timeout,3 schema,4 status/generation); bits3..6 zero|
|1..3|reserved zero|
|4..7|publication generation32bits|
|8..103|12monitor words64bits, DEV9 order|

Byte1370 is XOR of bytes0..1369; XOR of whole packet must be0. Packet sequence
is8bits modulo256 and is not a boot/session identity. Generation likewise wraps;
no reset-crossing freshness claim. Invalid RX bank generation/payload MUST be
zero, even if serializer inputs contain old data. Valid+nonzeroerror is illegal.
Monitor slot11 flags bits0..3 permitted, upper60bits reservedzero. Flags are
transported without treating them as a clean measurement window: hold/wait,
invalidation/expiry deltas and native RX counters remain acceptance criteria.
Length1371@115200baud takes119.01ms; default125MHz/divisor1085 actual baud is
about115207. Frame timing/deadlines of current KD08 hardware harness have NOT
been requalified for this format. No live capture command is changed.

New modules: PanelRxSpacingCollector serially acquires existing KD08 base
collector then DEV9 banks0,1,2 on one exclusive Wishbone bus. Replies are gated
to current owner. Per-reader deadlines are independent. Error in base/trace/one
spacing bank does not suppress unrelated validity. Overall collection comprises
sequential snapshots, not a simultaneous cross-clock RX snapshot. Published
fields are copied together at final completion; packet serializer latches them
atomically on start and ignores busy starts. Pipeline blocks a new collection
through UART completion. Link mask is sampled at publication, not at each RX
snapshot. CSR bank ownership must remain exclusive throughout collection.

Decode via scripts/decode_panel_rx_spacing.py only. KD08 decoder/capture and
hardware image are unchanged. Strict length/version/checksum/reserved-bit/error/
invalid-zero checks precede publication. Stream decoder handles arbitrary input
chunks, noise and checksum failures using explicit KD09 signature. XOR is error
detection only; it is not authentication or protection against all multi-bit
corruption. No crossbootidentity or synchronized observation-time promise.

Tests use sampled serial TX bits (not internal payload introspection), existing
archived KD07 counter and VHDL trace fixtures, and synthetic DEV9 words. Migen
serializer tests divisors4and7 verify atomicity, busy start, independent flags,
invalid-zero masking, strict decoder and resynchronization. Shared pipeline test
uses mocked Wishbone responses,5packets, base/trace/spacing1 faults and recovery.
The prior real VHDL DEV9->reader mixed test is separate; end-to-end real-bank
collector/UART mixed simulation and full platform integration remain pending.
No PHY tap, physical CDC/reset/timing/resource or hardware qualification here.

Follow-up in the same revision: full actual-bank-to-UART mixed simulation PASS
on Dell Vivado2025.2 XSim.5packets/6855sampled serial bytes; real VHDL DEV9 banks,
counter banks and trace recorder, stopped trace+RX1 clocks, independent validity,
resume/trace reset and counter-only failure checked. Host validates all12RXwords
per valid bank and7byte-chunk stream replay. Synthetic source payload/events,
not actual RX monitor/parser/PHY. See evidence/kd09-mixed-v1-2026-10-25/audit.json
and scripts/check_kd09_mixed_uart.py. Platform/reset tap/harness/physical
implementation qualifications remain pending; no live hardware format change.

2026-10-26 host follow-up: capture_panel_counters.py supports explicit9 while
retaining default2/legacy2..8, same lease/USB/TIOCEXCL/readiness/cleanup bounds.
New dependencies are lazy9-only so existing legacy bundles remain usable. Capture
publishes separate native_counter_window_valid, rx_spacing_transport_valid and
rx_spacing_window_clean. Requested9 capture success requires valid native and
fresh3-bank RX transport; dirty measurement flags do not erase raw/native evidence.
Clean interval window is conservative, may contain zero new pairs, and cannot
replace native CRC/source proofs or turn lifetime minimum into trial evidence.
PTY6modes, window negatives,7legacy suites and6CLIguards PASS with fakeUSB/lease,
no hardware. Analytic119ms UART/1Hz capacity budget is not measured HIL latency.
Evidence kd09-host-capture-v1-2026-10-26/result.json. Stable snapshot/raw replay/
trace/native traffic backend still require explicit9 support and scheduling tests;
no new hardware image or FPGA program from this follow-up.
