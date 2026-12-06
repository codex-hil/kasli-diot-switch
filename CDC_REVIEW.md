# CDC review and repairs

Vivado2025.2, XC7A200TFFG1156-3, prototype-v0.1-development.
Deployment: 11 physical 1000BASE-X ports plus CPU; SFP3 excluded.
This is a digital prototype review, not board, analog CDR or MTBF qualification.
Raw Vivado findings are retained. No CDC waivers or blanket false paths are used.

## Current RXER-v1 audit — 2026-10-20

The PHY-error abort path stays within each RX domain. Both changed designs
complete new synthesis/route and pass endpoint review,5ns datapath and4ns skew
bounds, with no newly unreviewed findings:
[learning ledger](evidence/full-11-rxer-v1-learning-real/cdc_review.json),
[flood ledger](evidence/full-11-rxer-v1-flood-real/cdc_review.json),
[learning bounds](evidence/full-11-rxer-v1-learning-real/cdc_physical.json),
[flood bounds](evidence/full-11-rxer-v1-flood-real/cdc_physical.json).
Counts/classes remain those reviewed below:484 Info,11 ability-bus warnings,
77 reset aggregation and11 fanout Critical findings,2134 mailbox payload and1463
RAM collision warnings. The88 raw Critical findings are retained, not waived.
Current source/test/resource/physical gates are recorded in
[evidence/rxer-qualification.json](evidence/rxer-qualification.json).
This is prototype evidence, not hardware or full-product signoff.

## CDC-v3 baseline implemented status

Both final `11-cdc-v3-*` modes complete synthesis and place/route with positive
internal setup/hold,48 checked Gray groups,5ns independent-clock datapath bounds
and no unexpected ignored live exceptions:
[learning physical audit](evidence/full-11-cdc-v3-learning-real/cdc_physical.json),
[flood physical audit](evidence/full-11-cdc-v3-flood-real/cdc_physical.json).

| Vivado finding | Previous learning route | Current learning and flood routes |
|---|---|---|
| CDC-1 unknown single-bit circuitry | 410 | 0 |
| CDC-2 missing ASYNC_REG | 187 | 0 |
| CDC-4 unknown multi-bit circuitry | 2 | 0 |
| CDC-7 async reset circuitry | 198 | 0 |
| CDC-10 logic before synchronizer | 176 | 77: reviewed reset assertion aggregation |
| CDC-11 launch fanout | 11 | 11: independent per-port snapshot requests |
| CDC-13 non-FF primitive crossing | 22 | 0 |
| CDC-15 enable-controlled structure | 132 | 2134: new held-data mailbox payload bits; old watchdog crossing removed |
| CDC-26 potential LUTRAM collision | 1463 | 1463: guarded packet RAM |

Current raw reports and endpoint ledgers:
[learning CDC](evidence/full-11-cdc-v3-learning-real/cdc_details.rpt),
[learning ledger](evidence/full-11-cdc-v3-learning-real/cdc_review.json),
[flood CDC](evidence/full-11-cdc-v3-flood-real/cdc_details.rpt),
[flood ledger](evidence/full-11-cdc-v3-flood-real/cdc_review.json).
Both retain88 raw Critical findings. They are reviewed intentional reset/fanout
structures, not suppressed messages. Classification accounts for synthesized
cell aliases and the LOW/HIGH physical halves of the same RAM128X1D, with both
endpoints required to belong to the same reviewed FIFO. No HDL or constraint
was altered to accommodate those report-name differences.

## Reproduced defects and repairs

1. Vivado re-encoded a registered Gray FIFO pointer as a one-hot FSM, adding
   combinational decoding before the synchronizer. `fsm_encoding="none"` now
   preserves the actual registered Gray bits. No arbitrary data bus is marked
   ASYNC_REG to hide a warning.
2. The descriptor FIFO could become apparently empty after filling a complete
   ring while the reader clock was stopped: 16 writes, zero reads after restart.
   Extended Gray pointers now include a wrap bit. Full compares the two upper
   inverted Gray bits; RAM addresses fold out the extra wrap bit. Physical RAM
   capacity is unchanged. [Reproducer](evidence/cdc-fifo-reset-diagnostic.log),
   [all seven depths passing](evidence/cdc-fifo-all-depths.log).
3. Statistics buses crossed directly into CSR logic. Each RX/TX bundle now uses
   `rtl/cdc_snapshot.vhd`: source-held payload, two-stage request/acknowledgment,
   destination capture before acknowledgment and no source overwrite until ACK.
   A source pending flag captures one cycle after the upstream snapshot update.
   Rapid updates coalesce. [Mailbox regression](evidence/cdc-snapshot-regression.log),
   [exact byte/frame counters and interval clear](evidence/cdc-statistics-snapshot.log).
4. Reset countdown logic was replaced by asynchronous assertion and a local
   release shift chain of HOLD_MIN+2 flops. It remains asserted with a stopped
   destination clock. [Reset regression](evidence/cdc-reset-regression.log).
5. The packet FIFO watchdog used input-domain reset_i in out_clk logic. It now
   uses local reset_o. [Stopped-RX flush/recovery](evidence/cdc-watchdog-regression.log).
6. Explicit synchronizer instances receive ASYNC_REG on cells, not only nets.
   LiteX clock-manager reset delays retain eight FDCE stages; the first two
   sampling cells are annotated in `gateware/cdc_clocking.py`.
7. PCS comma alignment is registered in TX, synchronized to RXUSRCLK2's domain
   (eth_rx_half in this PMA), then drives RXPCOMMAALIGNEN/RXMCOMMAALIGNEN. The
   installed AMD GTPE2_CHANNEL Verilog model specifies their setup/hold against
   RXUSRCLK2. Link status and the MII error expression are registered in their
   source domains before use by synchronizers/reset control.

The MII error-level register was a diagnostic-only CDC repair in CDC-v3.
RXER-v1 adds explicit frame-scoped invalidation through the same RX-domain CRC
engine error pipeline; see RX_ERROR_REVIEW.md. This is separate from the
stretched diagnostic signal and preserves the existing CDC protocols.
Adapters and diffs are reproducible from the pinned upstream dependencies with
`scripts/make_satcat5_adapters.py` (which calls make_cdc_adapters.py).

## Physical constraints

`scripts/cdc_constraints.tcl` replaces asynchronous clock groups with 5ns
max-delay-datapath-only bounds between independent primary clock trees, including
all their derived clocks. All48 descriptor Gray-pointer groups also receive
4ns bus-skew bounds:44 cross independent domains and4 belong to the CPU
queues entirely within sys. Vivado retains TIMING-33 on those four redundant
same-clock constraints; ordinary synchronous STA already checks those paths.
The4ns skew bound is below the8ns minimum pointer-update period in this configuration. Timing bounds cannot substitute for a correct CDC protocol.

Clock groups/false paths can override max delay; see AMD's
[asynchronous-signal constraints](https://docs.amd.com/r/2022.2-English/ug903-vivado-using-constraints/Constraining-Asynchronous-Signals)
and [exception precedence](https://docs.amd.com/r/2020.2-English/ug1387-acap-hardware-ip-platform-dev-methodology/Clock-Exceptions-Precedence-Over-set_max_delay).
`audit_route.tcl` retains bus-skew, ignored-exception, CDC and methodology reports.
Nonexistent clock-pair paths are expected; an overridden live constraint is not.
No required synchronous path is false-pathed to obtain positive slack.

## Endpoint review, without waiving tool findings

`scripts/classify_cdc.py` produces cdc_review.json from the raw detailed report.
Any new/unmatched warning or critical endpoint fails classification. A reviewed
entry does not turn a raw Critical finding into a tool Info result, and does not
claim hardware signoff.

| Remaining structure | Review and required evidence |
|---|---|
| OR of reset causes into the first local release flop PRE | Asynchronous assertion must work with a stopped clock. Watchdog, administrative and registered link causes feed local reset chains; release traverses destination flops. The OR is not a data path into a synchronizer D. Reset regression covers asynchronous pulses, short gaps and stopped clocks. Board reset pulse-width/startup behavior still needs qualification. |
| Statistics refresh launch fanout to per-port TX synchronizers | Per-port/per-direction interval snapshots are independent; a globally atomic all-port instant is not promised. There is no reconvergent control decision requiring identical sampling cycles. Software waits128 sys cycles with operating port clocks. |
| Migen 16-bit link-partner ability BusSynchronizer | Pinned Migen cdc.py holds ibuffer until the round-trip pong; data crosses two flops and output capture follows the extra ping stage. Source does not overwrite during an unacknowledged transfer. The 5ns payload bound is shorter than the8ns cycle. Existing digital BASE-X AN/forced/link-loss regressions exercise this unchanged PCS protocol. |
| Snapshot payload held_data_reg to received_data_reg | Bundled-data closed-loop mailbox, not separately synchronized binary counter bits. Payload has at least two destination cycles to settle before capture and is held until ACK returns. The5ns bound protects that window; unrelated-clock and stopped-clock unit tests check no torn/replayed words. |
| Input packet SelectRAM write/read | Read data is consumed only after committed descriptor availability. Reverted/bad-CRC data is not exposed as a packet; freed memory is returned through the FIFO protocol. Empty-address collisions may occur internally but are not consumed as valid words. Gray-pointer unit and full-switch byte/FCS scoreboards cover wrap, stalls, reset and recovery. This is protocol review and simulation, not a formal proof of all traffic schedules. |

The final repair's synthesized learning report has539 tool-recognized
single-bit crossings,77 reset-assertion aggregation findings,11 refresh-fanout
findings,11 Migen ability buses,2134 mailbox payload bits and1463 guarded RAM
bits. All non-info endpoints match the explicit review categories:
[synthesis ledger](evidence/full-11-cdc-v3-learning-real/synth_cdc_review.json).
The route audit independently rechecks the implemented endpoints and bounds.

The old reports contained unknown single/multibit data crossings, unsynchronized
reset circuitry and GTP primitive control crossings. Those are fixed in this
branch; exact current counts and physical bounds are recorded with the final
implementation reports, not inferred from an earlier source snapshot.

## Simulation scope and remaining limits

All final CDC regression groups pass. Learning2+CPU completes at160013ns,
learning11+CPU at154773ns and FLOOD_ONLY2+CPU at141037ns with unrelated clocks
and stopped-RX/reset/restart. The separate11-port common-clock congestion test
completes at190357ns:18/200 deliveries,182 exact overflows and clean recovery.
See [final test summary](evidence/cdc-test-results.json) and TEST_RESULTS.md.

The new switch_async_tb drives every physical port from an independent RX clock
(±100ppm) and TX clock (±200ppm). It compares physical preamble/payload/FCS and CPU
payload, overlaps ingress frames, checks learning/flood/multicast, bad CRC,
minimum/maximum frames, masks/link-down, and resets during an incomplete frame
while RX0 is stopped, then restarts it. Separate bounded congestion tests check
exact drops and recovery. These tests do not model analog metastability or CDR.

Snapshot data is coherent within each RX/TX bundle. A stopped port can leave a
previous coherent snapshot until its clock returns, or clear it if link/reset
asserts. Fast refreshes can coalesce and lose interval history; production
software needs a freshness/ready contract or a stopped-port policy. The present
interface has no busy/ready CSR and is not advertised as an atomic switch-wide
accounting API. Masks likewise are per-domain levels, not an atomic cross-port
commit; configure a loop-free topology before enabling redundant paths.

No bitstream or hardware test is authorized by positive internal timing alone.
Final platform startup/reset, boundary constraints, DRC, physical media behavior, required
diagnostics, long stress, actual four-core integration and physical media remain
separate open product gates. See ACCEPTANCE_STATUS.json.

## Methodology findings retained

The final learning/flood reports retain48/47 PDRC-190 findings. Every one is
release_pipe[7] to release_pipe[8] in the same reset chain: a nine-flop chain
cannot fit into one eight-flop slice. They are not first-to-second sampling
flop separation findings. `check_cdc_physical.py` rejects any other PDRC-190
structure and verifies the four TIMING-33 findings belong only to the same-clock
CPU queues. These redundant CPU skew constraints do not replace normal STA.

Other retained methodology findings are37 LUT-driven reset alerts,24 RAM output
register recommendations,115 missing boundary-I/O delays, and two RAM-retargeting
advisories in learning mode. Reset aggregation is reviewed above; external
reset electrical/startup behavior and temporary I/O boundaries remain open.
RAM recommendations are not timing violations in the measured routes. These
reports are not represented as a zero-warning production signoff.

RX diagnostics v1 synthesis review2026-10-20 (11physical+CPU,learning,W16,
Vivado2025.2,xc7a200tffg1156-3,source digest
f5cb4b9c2f851f4f7b15655e84f4566446ee88b363e2db89c27adc69e1c4560c):
new3520 CDC-15 payload warnings are exactly11physical banks*320bits. Each source
`switch_system/diagnostics[n].bank/mailbox/held_reg[b]` matches the same bank/bit
`data_reg[b]`. The CPU bank is same-clock and does not add asynchronous payload
warnings. The closed-loop source holds data until a subsequent accepted request;
ack returns through two destination flops before publication. New matcher requires
same bank/bit,depth0 and the existing5ns Max Delay Datapath Only exception. Negative
checks reject wrong-bit and wrong-port destinations. No waiver/false path added.

Raw synthesis counts:CDC3Info561,CDC6Warnings11,CDC11Critical11,CDC10Critical77,
CDC15Warnings5654,CDC26Warnings1463.88 raw Critical remain reviewed as before,
not removed. No unknown paths remain in the ledger. This is **synthesis endpoint
review**, not routed physical signoff: new place-and-route/timing/skew audits
remain running/pending. Original frozen RXER-v1 reports remain historical.

RXDIAG-v1 learning routed audit completed: endpoint ledger PASS with the same
3520 new held-payload paths (5654total CDC15). Raw88Critical remain retained.
Physical checker PASS:48Gray groups(44async+4CPU sameclock),max skew1.040ns,
minimum slack2.960ns,no unexpected ignored exceptions,WNS+.203/WHS+.028ns,
no_clock/internal_unconstrained0.48 late reset-chain slice spills match the
reviewed seventh/eighth-flop pattern; no new unknown endpoint finding. Evidence:
full-11-rxdiag-v1-learning-real/cdc_review.json and cdc_physical.json. This does
not close temporary-boundary DRC or board/analog qualification.

RXDIAG-v1 FLOOD_ONLY routed endpoint ledger and physical checks PASS.48Gray
groups(44async+4CPU sameclock),max skew0.877ns,min slack3.123ns,no unexpected
ignored exceptions,WNS+.096/WHS+.049ns,no_clock/internal_unconstrained0.
47late reset-chain slice spills retain the reviewed endpoint pattern; raw88
Critical are retained and reviewed,not waived. Full evidence in
full-11-rxdiag-v1-flood-real/cdc_review.json,cdc_physical.json and raw reports.
Both modes now have exact frozen-source implementation qualification; hardware
and temporary-boundary signoff remain open.
