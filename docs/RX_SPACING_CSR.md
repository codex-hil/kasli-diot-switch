# Optional RX spacing CSR — logical integration tested

`switch_system.RX_SPACING_DIAGNOSTICS` defaults false. When true, each physical
ethernet_port instantiates the passive rx_spacing_monitor and a separate DEV9
snapshot bank. CPU has no spacing monitor. Existing trailing generics/ports remain
optional; the new rx_reset_observed input defaults zero. The tap invalidates its
pairing on observed RX reset or RX disable, without driving the packet path.
The retained KD08 top/UART/bitstream has not been changed or programmed.

The platform must still supply real observed RX reset/link/enable information
before hardware qualification. Default-zero reset observation is not proof that
clock loss or a reset was recorded. RX link/admin enable reaches the tap through
the same existing rx_enabled port; independent physical observation is not inferred.

Each port occupies32 ConfigBus word registers on device9, base32*port_index.
The register_interface Wishbone WORD address is `9216+32*port_index+reg`.
For a byte-addressed mapping this corresponds to `36864+128*port_index+4*reg`;
use the actual bus adapter's addressing convention rather than mixing the two.

| Register | Read / write meaning |
|---:|---|
| 0 read | bit0 busy,bit1 valid,bit2 rejected,bit3 timeout,bit4 cancelled; other bits zero |
| 0 write | bit0 request,bit1 cancel,bit2 clear sticky rejected/timeout/cancelled |
| 1 | Successful publication generation,32-bit modulo counter; global reset clears |
| 2 | 12 exported64-bit words |
| 3 | Format0x00010000 |
| 4..27 | Low/high32-bit halves of slots0..11 from RX_SPACING_MONITOR.md |
| 28..31 | Reserved; reads return ConfigBus error |

Only byte strobe0 enables control writes. Request+cancel together or unsupported
control bits set rejected without executing that command. Request while busy
sets sticky rejected and preserves the outstanding transaction. Writes outside
control set rejected. Other port windows do not acknowledge or affect this bank.
`clear|request`=5 is supported. Clearing flags does not erase totals or valid data.

Valid in the CSR status denotes a coherent completed transport, not a clean
RX observation epoch. Before grading spacing, also reject payload slot11 hold/
wait-idle bits2/3 and any trial spanning an invalidation/expiry delta. The guarded
monitor admits events three RX cycles after observation; pending tokens may be
discarded around invalidation. Native RX counters remain the packet-count source.

A request immediately invalidates the published bank and starts a generic coherent
768-bit diagnostic_snapshot. The bank publishes only on a completed valid reply.
Published data remains stable until another request, cancel or global reset.
Data reads return zero whenever valid is false; an old generation number alone
never proves freshness. Read status/generation, the payload, and status/generation
again; reject busy/invalid, changed generation or diagnostic errors. Generation
is not a persistent identity or a cross-boot nonce. A cancel takes precedence over
publication in the same destination cycle and does not advance that generation.

Default timeout256 destination cycles bounds WAIT_REPLY. Completion on the deadline
has priority over timeout. On timeout the bank sets sticky timeout, invalidates
and zeros data, and resets only its own mailbox. The reset command is a registered
signal, not a combinational state decoder driving asynchronous reset pins. It is
held for4 destination cycles, then the bank waits4 release cycles and destination
mailbox readiness. A source clock stop does not prevent this local recovery.
A subsequent request may time out again if that source remains stopped.

Cancel uses the same diagnostic-only reset/recovery and preserves monitor history.
Global reset clears publication/generation/flags; mailbox recovery never resets
monitor totals, ethernet_port, the fabric, links or other ports. Underlying generic
mailbox itself has no timeout; the bounded behavior is supplied by this wrapper.
A late response from a timed-out/cancelled request cannot publish into a new bank.

GHDL4.1/LLVM18.1.8 on Dell verified:
- All24 halves, frozen publication, zero data while invalid, source stop/timeout,
  busy rejection, late response, cancel/recovery, strobe/address isolation and
  global reset with source stopped.
- Two fullP2/W8/4KiB learning switches, tap off/on, compared output valid and every
  output byte each cycle. Four64-byte-FCS frames traversed CRC/FDB/preamble/nativeTX
  with exact expected bytes and counts. RX0 clock stopped during a pending DEV9
  request while RX1→TX0 forwarding continued. RX1 CSR stayed independent; RX0
  resumed without losing lifetime EOF count or publishing an old reply.

Scope is finite functional simulation with functional RAM. It does not qualify
physical CDC, asynchronous reset/status/counter CE fanout, clock recovery, PCS/GTP,
full-board resource limits or routed timing. No new UART schema or physical build
has been assigned. The288LUT/789FF historical standalone figure is superseded. Guarded logicalP3
integration adds4052LUT/9666FF/0BRAM/DSP over the same core with diagnostics off;
this still excludes PCS/GTP/full-board implementation and timing.

Evidence: evidence/rx-spacing-integration-v3-2026-10-25/audit.json.
The v1 compile failure was testbench-only (dynamic indexed signal in falling_edge
under VHDL93); its exact sources/logs remain. V2 functional PASS is preserved;
V3 registers local reset and gives cancel publication priority, then repeats both
benches. Reproducer: scripts/run_rx_spacing_integration.py via dell-build; offline
audit: scripts/audit_rx_spacing_integration.py. Hardware KD08 remains unchanged.

Guard update: integration-v4 repeats both benches after adding synchronized
invalidation/event staging; the original v3 and its exact module/runner remain
archived. Counter CE reset-domain separation is verified post-synthesis; complete
platform/routed qualification is pending. See RX_SPACING_PLATFORM_REVIEW.md.

Optional panel reader prototype (2026-10-25):
`gateware/panel_rx_spacing_poller.py` reads one physical DEV9 bank. It clears
old sticky flags and requests a snapshot with control5, checks fresh changed
generation, schema/count, all24 data halves, then final generation and status.
It requires exclusive ownership of that bank throughout the read; generation
checks cannot establish freshness across a global reset or competing CSR writer.
Every failure publishes valid0/data0/generation0. One total cycle deadline covers
all transfers and status polling. It never resets forwarding or the PHY; the
existing bank independently bounds outstanding mailbox requests. A later start
can recover after the bank becomes idle. Starts while busy are ignored.

Reader valid means transport consistency only: payload flags, invalidation/expiry
deltas and native packet counters still govern measurement-window acceptance.
The reader deliberately preserves monitor hold/wait flags in valid payloads.
No UART version, panel wiring or hardware candidate is changed by this module.
Small local Migen simulation:3ports×13transactions PASS including generation
wrap, bus/status/schema/count faults, stale/changed generation, final invalidation,
timeout, ignored busy start and subsequent recovery. Verilog generation PASS.
Evidence: `evidence/rx-spacing-poller-v1-2026-10-25/result.json`.
This mocked-bus result is separate from the VHDL bank/system tests above; a real
bank-to-reader mixed-language test and versioned UART integration remain pending.

Mixed-language follow-up: `evidence/rx-spacing-mixed-v2-2026-10-25/audit.json`
verifies actual DEV9 VHDL mailbox/bank/Wishbone to generated Migen reader in
Dell Vivado2025.2 XSim. Exact12x64bits, port2 write/address isolation, source
clock stop -> bank timeout error4/zero invalid payload, resume -> new valid
snapshot PASS. Synthetic live payload only; no UART, actual RX frame stimulus,
physical implementation or hardware qualification. V1 stopped at elaboration
because default runtime lacked GCC; identical pinned inputs PASS with existing
private XSim GCC image. Failure log retained. Audit script checks both logs and
local/remote source hashes. Reproducer: prepare_rx_spacing_mixed.py followed by
fresh Dell private-runtime test_rx_spacing_mixed.tcl under shared build lock.
