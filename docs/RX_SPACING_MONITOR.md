# Passive RX spacing monitor — standalone prototype

Implemented in rtl/rx_spacing_monitor.vhd, now optionally connected to
ethernet_port/switch_system via RX_SPACING_DIAGNOSTICS (default false) and DEV9.
See [RX_SPACING_CSR.md](RX_SPACING_CSR.md). UART/platform mapping and physical
qualification remain pending; retained KD08 hardware is unchanged.
Default:1526 raw GMII active bytes,64-bit interval timer, local125MHz RX clock.
The module has only input observations and a768-bit diagnostics output; it never
controls the packet path. Two source edges and a sampled idle boundary are
required after any pairing invalidation before accepting another frame.

Reset-domain qualification update (2026-10-25): the original direct pairing-hold
fanout to retained counter CEs was found in synthesis and removed. A two-stage
ASYNC_REG guard synchronizes the hold into the global-history reset domain; a
three-stage event/payload pipeline lets this guard veto/flush boundary events.
Counter updates arrive three source cycles after the observed event. Totals and
minimum remain atomic for admitted events. Invalidation can discard in-flight
diagnostic events; a measurement window with invalidation deltas or source
hold/wait-idle flags must not be graded as a clean spacing observation. These
are diagnostic observations, not a replacement for native RX packet counters.
Eight invalidation-phase simulations and retained-counter CE netlist checks pass.
This is structural/logical qualification, not routed/analog/metastability signoff.

A matching frame has exactly TARGET_RAW_BYTES active cycles and no RX_ERROR
on any active byte or the first idle/termination cycle. Oversize length saturates
at TARGET+1, so a jumbo cannot wrap into a match. Idle errors outside a frame do
not poison its successor. Length/no-RX_ERROR does not check preamble contents,
CRC, destination/source MAC or test identity. Existing CRC and traffic counters
remain necessary context; call these MTU-shaped raw frames, not valid test frames.

Intervals are EOF-to-EOF local source cycles between consecutive matching frames.
A nonmatching frame invalidates pairing. An interval timer expiry invalidates the
old anchor, records an expiry and does not classify a wrapped short interval.
If expiry coincides with a matching EOF, that frame starts a new anchor. The timer
width is reduced only for unit overflow tests; default export remains64-bit.
There is no absolute cross-port timestamp. At125MHz one interval cycle is8ns.

The raw reset_p asynchronously asserts global history reset with synchronized
release. invalidate_p asynchronously clears the partial frame/interval anchor,
not lifetime history. Caller will combine verified link/reset/disable observations
for this input. A pulse entirely inside a source clock stop remains held until
source clocks return. This is pairing recovery, not clock-loss detection by a
clock that has itself stopped. Integration must provide the observation signals.

| 64-bit slot | Meaning |
|---:|---|
| 0 | Admitted raw EOF events outside invalidation recovery |
| 1 | Length-matching frames without RX_ERROR |
| 2 | Valid consecutive-frame interval pairs |
| 3 | Cumulative intervals strictly below2000 cycles |
| 4 | Cumulative intervals strictly below3125 cycles |
| 5 | Cumulative intervals strictly below5000 cycles |
| 6 | Cumulative intervals strictly below6250 cycles |
| 7 | Completed frames with RX_ERROR, any length |
| 8 | Pairing invalidations: nonmatch EOF, interval expiry, observed held invalidation episode |
| 9 | Lifetime minimum interval, all ones until a valid pair |
| 10 | Interval timer expiries |
| 11 | Flags bit0 armed,bit1 minimum-valid,bit2 invalidation hold,bit3 waiting for idle; others zero |

Totals wrap modulo2^64. Simultaneous invalidation causes coalesce. Repeated
asynchronous assertions while already held coalesce; slot8 is not a raw pulse
counter. A fragment discarded by invalidation is not counted as a complete EOF
or an error frame. Pairing starts again only after idle. Only global reset clears
totals and minimum. Use minimum-valid to distinguish the sentinel from a valid
maximum-width value. Lifetime minima predating a trial cannot be attributed to it;
use coherent before/after counter deltas in a verified common epoch.

Qualification so far:
- GHDL4.1/LLVM18.1.8 on Dell: nine exact interval/threshold boundaries, length
  TARGET-1/TARGET/TARGET+1 and jumbo saturation, first/middle/termination error,
  idle error, minimum persistence and cumulative bins, asynchronous/held/stopped-
  clock invalidation, fragment resynchronization, reduced4-bit interval maximum/
  overflow/coincident EOF/recovery and stopped-clock global reset passed.
- Generic768-bit diagnostic_snapshot:62 coherent captures during200 changing
  frame updates, final199 pairs; counter/threshold/minimum relations passed.
- Historical standalone prototype synthesis was288LUT/789FF before this guard.
  Current guarded monitor hierarchy in pairedP3 logical integration measures
  501LUT/1001FF per monitor. Full three-port monitor+mailbox+CSR delta is
  4052LUT/9666FF/0BRAM/DSP. Neither is a full PCS/GTP subsystem budget or routed
  timing result; see evidence/rx-spacing-logic-synth-v2-2026-10-25/audit.json.

Optional source-local tap and DEV9 coherent readout with bounded diagnostic-only
timeout/cancel now pass logical integration tests; physical qualification remains. Existing generic
mailbox has no timeout: unit tests require BUSY and no fabricated freshness while
RX is stopped. Do not reset the forwarding fabric to recover a diagnostic request.
Async invalidation affects tracking/status asynchronously; review its complete
status/event/counter CE fanout and snapshot validity during integrated physical
reset/CDC qualification. RTL simulation is not metastability/glitch/MTBF proof.
Then test full-switch port isolation/traffic equivalence and perform complete
subsystem synthesis, place/route, CDC/reset constraints and timing checks before
loading a candidate. DEV9 is documented in RX_SPACING_CSR.md; no new UART version is assigned.

Current guarded evidence: evidence/rx-spacing-unit-v4-2026-10-25,
rx-spacing-integration-v4-2026-10-25 and rx-spacing-logic-synth-v2-2026-10-25.
Historical standalone evidence: rx-spacing-unit-v2-2026-10-25 and
rx-spacing-synth-v1-2026-10-25. Initial directed v1 evidence and exact
source copies are preserved. Reproducer: scripts/run_rx_spacing_unit.py on Dell;
offline audit: scripts/audit_rx_spacing_unit.py.
