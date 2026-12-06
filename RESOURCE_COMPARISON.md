# Resource comparison

Measurements use **Vivado2025.2, xc7a200tffg1156-3**. Prototype version is
`prototype-v0.1-development`; Stage0 version is `stage0-benchmark-v1`.
Each prototype directory contains exact frozen sources and a SHA-256 manifest.
No author-reported utilization is substituted for a local measurement.

Device capacities:134600 LUT,269200 FF,365 BRAM36-equivalent,740 DSP.
Whole-subsystem ceilings:67300 LUT,134600 FF,182.5 BRAM36,370 DSP.
GTP and clocks are checked separately; capacities are16 GTP,32 BUFG,10 PLL,10 MMCM.

## Current PHY-error repair: RXER-v1, measured2026-10-20

Vivado2025.2,xc7a200tffg1156-3,11 physical ports plus one logical CPU port,
prototype-v0.1-development/RXER-v1. New reports include the explicit PHY-error
abort chain, prior CDC repairs and all implemented prototype switching/PCS/GTP,
framing, management and clock logic. No existing RISC-V SoC is included.

| Mode | Synth LUT / FF / BRAM36 | Routed LUT / FF / BRAM36 | WNS / WHS ns | GTP | BUFG / PLL / MMCM |
|---|---|---|---|---|---|
| [Learning](evidence/full-11-rxer-v1-learning-real/source_manifest.json) | 31590 / 29069 / 24 | 28966 / 28850 / 24 | +0.258 / +0.061 | 11 | 22 / 7 / 6 |
| [FLOOD_ONLY](evidence/full-11-rxer-v1-flood-real/source_manifest.json) | 29387 / 27410 / 24 | 26792 / 27191 / 24 | +0.472 / +0.049 | 11 | 22 / 7 / 6 |

Both modes use0 DSP and pass all measured resource ceilings in both synthesis
and route: [budget checks](evidence/selected-rxer-resource-budget.json).
Routed whole-device LUT/FF/BRAM percentages are21.52/10.72/6.58 for learning and
19.90/10.10/6.58 for flood. FLOOD_ONLY saves2174 routed LUT and1659 FF, no BRAM.
The learning repair adds45 FF versus CDC-v3 while its routed LUT count decreases9.
These are complete implemented prototype measurements, not estimates or resource
proof for the remaining requirements or actual four-core coimplementation.
No power consumption is measured. [Qualification](evidence/rxer-qualification.json).

## Previous CDC-v3 repair revision: synthesis and route

The previous repair snapshot is `11-cdc-v3-*`, Vivado2025.2,
xc7a200tffg1156-3,11 physical ports plus CPU. Both full subsystem synthesis
reports include the closed-loop counters, corrected descriptor FIFO/reset,
watchdog, real PCS/GTP and clock trees. These measurements are not estimates.

| Mode | Synth LUT | FF | BRAM36 | DSP | GTP | BUFG / PLL / MMCM |
|---|---|---|---|---|---|---|
| [Learning](evidence/full-11-cdc-v3-learning-real/source_manifest.json) | 31615 | 29024 | 24 | 0 | 11 | 22 / 7 / 6 |
| [FLOOD_ONLY](evidence/full-11-cdc-v3-flood-real/source_manifest.json) | 29332 | 27366 | 24 | 0 | 11 | 22 / 7 / 6 |

Both pass the automatic half-device budget check:
[measured synthesis budget](evidence/cdc-v3-synthesis-budget.json).
Current implemented results:

| Mode | Routed LUT | FF | BRAM36 | Whole-device LUT / FF / BRAM % | WNS / WHS ns |
|---|---|---|---|---|---|
| [Learning](evidence/full-11-cdc-v3-learning-real/route_utilization.rpt) | 28975 | 28805 | 24 | 21.53 / 10.70 / 6.58 | +0.558 / +0.048 |
| [FLOOD_ONLY](evidence/full-11-cdc-v3-flood-real/route_utilization.rpt) | 26765 | 27147 | 24 | 19.88 / 10.08 / 6.58 | +0.565 / +0.039 |

[Both synth and route budget checks](evidence/selected-cdc-v3-resource-budget.json)
pass. Each mode uses11 GTP,22 BUFG,7 PLL and6 MMCM; these clock counts are
checked against full-device capacities separately. No DSP is used. FLOOD_ONLY
saves2210 LUT and1658 FF after routing, with unchanged BRAM. Learning remains
preferred. Compared with the earlier learning route, coherent mailboxes add
5625 FF overall while LUT decreases142; correctness is not traded for lower FF.

These are the implemented prototype's results, not fit or timing proof for the
remaining required features or a combined SoC. Earlier source versions below
retain their own route results and are not current-source qualification.

## Previous 11 physical + CPU subsystem

Both previous `11-global-*` configurations include real physical PCS/GTP, framing, clocking,
CPU stream, Wishbone/current statistics and switching dataplane. They use a
16-byte shared path at125MHz,64-entry FDB in learning mode,2KiB ingress/4KiB
egress per port and16 packet descriptors. VLAN/PTP/PAUSE/priority queues are off.
The explicit sys BUFG feeds both PHY system logic and switch_system.clk.

| Mode | Synth LUT / FF / BRAM36 | Routed LUT / FF / BRAM36 | Routed whole-device LUT / FF / BRAM % |
|---|---|---|---|
| [Learning](evidence/full-11-global-learning-real/source_manifest.json) | 31889 / 24030 / 24 | 29117 / 23180 / 24 | 21.63 / 8.61 / 6.58 |
| [FLOOD_ONLY](evidence/full-11-global-flood-real/source_manifest.json) | 29618 / 22376 / 24 | 26905 / 21398 / 24 | 19.99 / 7.95 / 6.58 |

Both use0 DSP,11 GTP,**22 BUFG / 7 PLL / 6 MMCM**. They met the measured resource
ceilings and internal routed setup/hold checks for that earlier source version. See TIMING_REPORT.md for slack
and the remaining boundary/CDC gates. The automatic budget check validates both
the device header and measured counts: [JSON](evidence/selected-resource-budget.json).

FLOOD_ONLY saves2271 LUT/1654 FF at synthesis,2212 LUT/1782 FF after routing,
and no BRAM. Learning remains the preferred mode: its modest extra cost preserves
selective forwarding. Multiple saturated flooding inputs necessarily oversubscribe
outputs; lower area does not imply equivalent lossless pair throughput.

These are complete **implemented prototype** subsystem counts, not a finished
product: timed aging, full required diagnostics, platform startup and actual
SoC integration remain open. Do not claim the final required subsystem's fit
until those features are included and measured. No power measurement exists.

## Scaling matrix

All rows below were actually synthesized with one logical CPU port. They use the
same six adapted core files. The `verified` snapshots precede explicit global
system-clock distribution, so their clock trees are historical, not current
board qualification. The11-global and subsequent CDC-repair builds supersede that clock topology.

| Physical + CPU | Shared bytes | Mode | Synth LUT | FF | BRAM36 | GTP | BUFG / PLL / MMCM |
|---|---|---|---|---|---|---|---|
| 2 + 1 | 4 | Learning | 7369 | 6998 | 4.5 | 2 | 4 / 2 / 1 |
| 4 + 1 | 8 | Learning | 11022 | 10313 | 10 | 4 | 10 / 3 / 2 |
| 8 + 1 | 16 | Learning | 24477 | 18634 | 18 | 8 | 15 / 5 / 4 |
| 11 + 1 | 16 | Learning | 31889 | 24030 | 24 | 11 | 21 / 7 / 6 |
| 11 + 1 | 16 | FLOOD_ONLY | 29618 | 22376 | 24 | 11 | 21 / 7 / 6 |
| 12 + 1 | 16 | Learning | 34208 | 25829 | 26 | 12 | 24 / 8 / 6 |
| 12 + 1 | 16 | FLOOD_ONLY | 31914 | 24165 | 26 | 12 | 24 / 8 / 6 |

Reports/manifests are under evidence/full-N-verified-MODE-real. DSP is zero in all
rows. Twelve physical ports without CPU were not separately measured; twelve
with CPU are comparison points. SFP3 is excluded from deployment by user decision.
Historical routes, failed placements and alternate snapshots are retained in
[evidence/subsystem-comparison.md](evidence/subsystem-comparison.md) and its JSON.

## Mandatory Stage0 candidate benchmark

These preceding fabric-only OOC measurements exclude physical PCS/GTP/platform
and must not be interpreted as whole-subsystem totals. Source revisions and
candidate-specific features/buffering are in the survey and benchmark manifest.

| Fabric/configuration | Synth LUT / FF / BRAM36 / DSP | Routed LUT / FF / BRAM36 / DSP |
|---|---|---|
| SatCat5,13 ports,128-bit shared core | 19908 / 10720 / 26 / 0 | 17591 / 10471 / 26 / 0 |
| mcjtag CRC repair,16 active slots | 11756 / 10471 / 8.5 / 0 | 11787 / 8407 / 8.5 / 0 |
| Corundum VOQ,13 byte ports | 5460 / 5434 / 84.5 / 0 | 5318 / 5434 / 84.5 / 0 |
| AXI RAM,13 ports,SPEEDUP16 | 15302 / 12467 / 14.5 / 0 | 15054 / 12463 / 14.5 / 0 |

SatCat5 was selected before prototype adaptation. mcjtag fails125MHz setup in
this build and needs the recorded CRC parameter repair. Corundum lacks required
learning/replication; AXI RAM lacks Ethernet forwarding policy. Their smaller
logic totals do not establish functional eligibility. Initial aborted builds
with mixed-family primitives are excluded from valid Stage0 measurements.

## Four-core integration context

A read-only existing SMP4 report on **XC7A100T FGG484 -2** measures19861 LUT,
17361 FF,51 BRAM36,16 DSP,8 BUFG,2 PLL,1 MMCM. It is a different package/DDR/clock
target, not DIOT coimplementation. Adding its values to the corrected11-port
learning synthesis gives51750 LUT,41391 FF,75 BRAM36,16 DSP,30 BUFG,9 PLL,7 MMCM
before removing/reusing the old Ethernet PHY. This is arithmetic context only.

A real combined DIOT build remains NOT_RUN. Clock count headroom cannot prove
placement, DDR compatibility or integrated timing. Neither external project was
modified. Actual combined hierarchical reports and testing remain mandatory;
see INTEGRATION_GUIDE.md for the integration boundary and required procedure.

### RX diagnostics v1 — new full-subsystem synthesis (2026-10-20)

Vivado2025.2,xc7a200tffg1156-3,11physical1000BASE-X+CPU,W16,learning,
label`11-rxdiag-v1-learning-real`. Includes real LiteEth PCS/GTP,SatCat5 fabric,
CPU/management and the new per-port5x64-bit RX diagnostic banks/mailboxes.
Frozen source digest:`f5cb4b9c2f851f4f7b15655e84f4566446ee88b363e2db89c27adc69e1c4560c`.

|Measured synthesis resource|Used|Subsystem maximum|
|---|---:|---:|
|LUT|33745|67300|
|FF|41588|134600|
|BRAM36 tiles|24|182.5|
|DSP|0|370|
|GTP|11|16 physically available|
|BUFG|22|32 device limit|
|PLL|7|10 device limit|
|MMCM|6|10 device limit|

Measured synthesis resource gate PASS; raw report and machine check:
`evidence/full-11-rxdiag-v1-learning-real/synth_utilization.rpt` and
`synth_resource_budget.json`. These are **synthesis**, not route/timing results.
Compared with frozen RXER-v1 learning synthesis31590LUT/29069FF/24BRAM,
this measured build adds2155LUT and12519FF; BRAM is unchanged. Functional P2/W4
counter acceptance passes; whole11-port sustained tests and actual SoC resource
coexistence remain unproven. FLOOD_ONLY remeasurement also remains pending.

RX diagnostics v1 learning **measured route** (same frozen source/part/toolchain
and11physical+CPU configuration above):31091LUT,41369FF,24BRAM36,0DSP,11GTP,
22BUFG,7PLL,6MMCM. All resource gates pass. Raw implement_full outputs are named
`placed_route_*`; `route_utilization.rpt` and `route_timing.rpt` are explicit
relative symlinks to those exact reports for existing audit tools. `route.dcp`
is likewise an ignored local alias of placed_route.dcp; no second routing or
report rewriting is implied. Flood synthesis and learning routed CDC audit are
in progress, so a two-mode final qualification is not claimed.

RXDIAG-v1 FLOOD_ONLY full11physical1000BASE-X+CPU,W16,Vivado2025.2,
xc7a200tffg1156-3,source digest
5397410ee882343675ee7de6ead74e7bc5ccbacfa497b85347b7813c969d4553:

|Stage|LUT|FF|BRAM36|DSP|GTP|BUFG|PLL|MMCM|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|Measured synthesis|31444|39930|24|0|11|22|7|6|
|Measured route|28845|39711|24|0|11|22|7|6|

Both measured resource gates pass. Compared with RXDIAG-v1 learning route,
flood saves2246LUT and1658FF and uses the same BRAM and clock resources. Raw
reports,source manifest and frozen source are in full-11-rxdiag-v1-flood-real.
Routed flood timing reports WNS+.096/WHS+.049ns,TNS/THS0; final routed CDC audit
is pending at this checkpoint. Source integrity check confirms all57 recorded
inputs match live and frozen copies for each mode (rxdiag-source-integrity.json).


### FDB-v1 learning implementation — 2026-10-21

Vivado2025.2, xc7a200tffg1156-3, 11 physical 1000BASE-X ports + logical
CPU, W16. Frozen source digest `54fa47b13c8c49f453d00194fc5301c96bbd579cbb4b8d56da1ea37b94d26f39`; all manifest inputs still match.
Synthesis: 34967 LUT, 47167 FF, 24 BRAM. Place-and-route: 32324 LUT
(24.02% of device), 46948 FF (17.44%), 24 BRAM (6.58%), 0 DSP.
11 GTP, 22 BUFG, 7 PLL and 6 MMCM. All resource gates pass.
WNS +0.234 ns, WHS +0.039 ns, TNS/THS zero; no unclocked or unconstrained
internal endpoints. Physical CDC check passes: 48 Gray groups (44 async),
maximum skew 0.993 ns against 4 ns bound, no unexpectedly ignored exceptions.
Endpoint review has zero unreviewed paths; 88 raw critical CDC findings remain
explicitly retained and structurally reviewed, not suppressed.
This is an internal prototype implementation with temporary boundary pins,
not a board-safe bitstream, external-I/O signoff or integrated RISC-V fit.
New FLOOD_ONLY synthesis is running; do not substitute older flood measurements.
Evidence: [FDB-v1 implementation](evidence/fdb-v1-learning-implementation.json).


2026-10-21 FDB-v1 FLOOD_ONLY synthesis completed: Vivado2025.2,
xc7a200tffg1156-3, 11 physical + CPU, W16, source digest `1633ae2dc826e4c70183fddfd3f04675242a0827a6ff6f76c2c9450de87c61ab`.
32624 LUT, 45510 FF, 24 BRAM, 0 DSP, 11 GTP, 22 BUFG, 7 PLL, 6 MMCM.
All synthesis resource gates pass. These are synthesis measurements only;
place-and-route session44081 and synthesis CDC audit62279 are now running.
Logs full-11-fdb-v1-flood-route.log and full-11-fdb-v1-flood-synth-audit.log.
Next collect route, establish route aliases and run audit_route.tcl, CDC
classification and physical checker; do not claim flood timing before completion.

Added CAD-derived panel3 pin plan profiles/kasli_diot_panel3.json, covering
only SFP0..2 bank113 and direct OSC2 reference, UART and released backplane
I2C. It is not a top or loadable image. Next offline work is diagnostic top
with local clock/reset qualification and observable PCS state. No HW accessed.


### FDB-v1 both modes implemented — 2026-10-21

Vivado2025.2, xc7a200tffg1156-3, 11 physical + CPU, W16.
FLOOD_ONLY frozen digest `1633ae2dc826e4c70183fddfd3f04675242a0827a6ff6f76c2c9450de87c61ab`: routed 30050 LUT, 45291 FF, 24 BRAM,
0 DSP, 11 GTP, 22 BUFG, 7 PLL, 6 MMCM. WNS +0.372 ns, WHS +0.050 ns,
TNS/THS zero; no unclocked/unconstrained internal endpoints. CDC physical
checks pass, max Gray skew1.097 ns /4 ns bound, zero unreviewed CDC endpoints.
Together with learning (32324 LUT,46948 FF,24 BRAM; +0.234/+0.039 ns),
both FDB-v1 modes pass internal implementation gates. FLOOD_ONLY saves
2274 routed LUT and1657 FF, with identical BRAM allocation. Raw warnings
remain retained. Neither benchmark top is board-qualified; no SoC co-fit or
physical throughput claim. Evidence: [both-mode record](evidence/fdb-v1-qualification.json).


### Sequence-checked high-rate physical forwarding — 2026-10-21

On retainedV3, one directed enp21s0→enp23s0 pair passed10,000frames at
10,000pps and100,000frames at80,000pps, all1514BwithoutFCS. C AF_PACKET
receiver verified unique sequences, headers/length, no missing/duplicate/
reordered/malformed frames, zero socketdrops. FPGA RX matched exactly
10,000 and100,000 checkedEOF onphysicalport0, zerootheringress andzero
CRC/PHY/revert/overflowdeltas. Both ownedpktgeninstances cleaned/unloaded.

High-rate first-to-lastreceive interval1.250058778s implies approximately
79,995pps and984.26Mb/s counting24B/framewireoverhead. This is a hostreceive
interval estimate, not hardwaretimestampedwire-rate calibration. It establishes
a finite near-line-rate single-direction case, not full1Gb/s/full-duplex,
smallpacket,parallelpairs orthree-stream qualification. NoFPGAreload/reset/
NICtuning/managementchanges. Allleases/SSHreleased. Evidence
pktgen-sequence-summary.json andrawpktgen-sequence-2026-10-21/.
Next addbidirectional/multi-device generator ownership and matchingreceivers,
then minimum-size cases with explicit host-drop classification.

Full11 MACresetfixed learning routePASS:32366LUT/47146FF/24BRAM,0DSP,
11GTP/22BUFG/7PLL/6MMCM,WNS+.351/WHS+.043ns, maxGrayskew1.285ns.
Physicalbounds andendpointCDC reviewPASS, raw88critical findings retained,
source35b4049d85ed68cf28abfea9a84145dd9adbb2ccb48686803470e5fec85db827.
Stilltemporaryboundary,notloadableboardqualification/SoCfit. FreshMACreset
FLOOD_ONLY synthesis89756 RUNNING, logfull-11-macreset-v2-flood-synth.log.
Next resourcegate/route/CDC; previousoldfloodnumbersnotcurrent.

## Reset-fixed full11 FLOOD_ONLY remeasurement — 2026-10-21

Vivado2025.2, XC7A200TFFG1156-3, 11 physical BASE-X/GTP + one enabled logical
CPU port. Exact source digest and frozen input manifest accompany
[evidence](evidence/macreset-v2-flood-qualification.json).
Synthesis:32679 LUT/45708 FF/24 BRAM. Routed:30098 LUT/45489 FF/24 BRAM,
0DSP,11GTP,22BUFG,7PLL,6MMCM. All four percentage-limited resources are below
50% of the complete FPGA. Compared with reset-fixed learning, flooding saves
2268 routed LUT and1657 FF, with no BRAM saving. No quad-core SoC coimplementation
has been measured. Temporary logical boundary pins prevent board signoff.

## Panel3 width8 candidate and remote implementation — 2026-10-21

Local Vivado2025.2 synthesis of the frozen panel3-switch-v3-w8 candidate,
XC7A200TFFG1156-3,3physical ports with logical CPU disabled:
8096LUT,13055FF,8BRAM. Synthesis only; no timing or hardware PASS implied.
Placement/routing submitted on the shared Dell192.168.2.7 Vivado2025.2 host,
using its common `.vivado-build.lock`,8tool threads and a separate NVMe job.
[Job/input checkpoint hash](evidence/panel3-switch-v3-w8/remote_job.json).
Source generation remains local; no JTAG or device action is delegated.
Do not modify or synchronize into this active remote job. Fetch resulting
reports and checkpoint after exit0, then review timing/DRC/CDC before any use.

## Dell comparison measured — 2026-10-21

Identical frozen panel3 W8 inputs, Vivado2025.2,4threads on both computers:
Optiplex `synth_design`146s, Dell106s. Single-run wall-time speedup1.377×,
27.4% less elapsed time. This excludes queue/SSH/transfer/startup and is not
an isolated repeated CPU benchmark; host load/cache may affect the result.
Dell8-thread P&R on the Optiplex synthesized checkpoint: placement43s,
routing96s. No identical-input Optiplex P&R measurement, so no P&R speedup claim.

Routed W8:7181LUT/12280FF/7BRAM, versus retained W4's7068/12130/5.
WNS+0.326ns/WHS+0.044ns,zeroTNS/THS;12Gray bounds PASS,maximum skew2.016ns.
Overall candidate gate FAIL pending endpoint review: reset_request register
replication changes17fanout CDC findings. Existing strict classifier rejects
these; no waiver or candidate load. Source/hash records and15downloaded
artifact hashes verified in `evidence/panel3-switch-v3-w8`.

## User resource-budget update — 2026-10-21

User authorizes slightly exceeding the original50% occupancy target if useful.
No new numeric ceiling was specified. Original threshold comparisons remain in
reports; any measured excess and impact on remaining RISC-V capacity must be
explicit. Current panel and full11 benchmark results remain below that target;
this permission does not establish actual SoC coimplementation fit.

### 2026-10-23 FDB policy revision: NOT_MEASURED

switch_core now explicitly selects TCAM_REPL_WRAP instead of default PLRU.
Existing measured reports retain their original revision/configuration and do
not validate this new source. No LUT/FF/BRAM reduction is claimed. Re-synthesis
and implementation must cover the full selected subsystem before loading it.
Functional64-entry capacity/update/eviction regressions pass with both functional
and original Xilinx RAM models; these are not resource measurements.

### 2026-10-23 cyclic FDB, three-panel subsystem — measured

Revision ae79f9c, Vivado2025.2 on Dell,4 threads,xc7a200tffg1156-3.
3 physical1000BASE-X ports including PCS/GTP/telemetry; CPU disabled;W8 core125MHz,
2KiB ingress/4KiB egress,64-entry cyclic FDB. Source digest
0d1da74e7bc22167b798ab00d36a074dd8bec6fd494aa89267d39abb5076aa85.

|Stage|LUT|FF|BRAM36 tiles|DSP|GTP|BUFG|PLL|MMCM|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|Synthesis|8001|12967|8|0|3|19|6|0|
|Routed|7098|12171|7|0|3|19|6|0|

Measured routed delta vs prior panel3-switch-v3-w8:−83LUT,−109FF, no change in
listed BRAM/DSP/clock/transceiver counts. This subsystem meets50% resource caps;
new-policy full11+CPU and four-core SoC integration remain NOT_MEASURED.
Wall invocation times: synthesis137.79s, implementation173.97s,total311.76s;
exclude lock wait and interrupted initial attempt. Different source revision:
these timings are not a controlled computer-speedup comparison.
[Reports, manifest and remote/local hash verification](evidence/panel3-switch-wrap-v2-2026-10-23/build_state.json).

### 2026-10-23 cyclic FDB,11 physical+logical CPU — synthesis measured

Revision81b6467,Vivado2025.2,Dell4threads,xc7a200tffg1156-3;8DIOT+3SFP plus active
logicalCPU,W16 core125MHz,2KiB ingress/4KiB egress,64-entry cyclic FDB.
Synthesis34936LUT/47285FF/24BRAM/0DSP,11GTP/22BUFG/7PLL/6MMCM;limits checker PASS.
Place-and-route is RUNNING, no new routed timing/budget signoff yet. This is the
full switch subsystem with external CPU stream, not four-core RISC-V coexistence.
Temporary boundary I/O is not board-ready and no bitstream is emitted.
[Live build state and exact source manifest](evidence/full11-wrap-v1-2026-10-23/build_state.json).

### 2026-10-23 cyclic FDB full11+CPU — routed measurement

Revision81b6467,Vivado2025.2,Dell4threads,xc7a200tffg1156-3;11physical1000BASE-X
(8DIOT+3SFP)+active logicalCPU,W16 core125MHz,2KiB ingress/4KiB egress,cyclic64FDB.
Source digest0543f4d8c89e118cbc30892d9e53ce96f64e52640684d56a08596ccb07b3efe6.

|Stage|LUT|FF|BRAM36 tiles|DSP|GTP|BUFG|PLL|MMCM|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|Synthesis|34936|47285|24|0|11|22|7|6|
|Routed|32279|47066|24|0|11|22|7|6|

Measured full subsystem fits50% LUT/FF/BRAM/DSP caps;clock counts separately fit
and placement completes. Routed delta vs full-11-macreset-v2-learning-real:
−87LUT/−80FF,other listed counts unchanged. Logical CPU stream is included; the
quad-core RISC-V itself is NOT included and coimplementation remains NOT_RUN.
Temporary external boundary IO is not board-ready. Internal timing/CDC audit PASS;
raw boundary DRC criticals retained. Wall synthesis196.28s/implementation454.57s,
excluding lock wait; no controlled speedup claim against different sources.
[Reports,pins and qualification](evidence/full11-wrap-v1-2026-10-23/internal_qualification.json).

2026-10-23 — Measured diagnostic panel KD03, frozen c2b93d0+source-manifest
93575e47...06fb9, Vivado2025.2 Dell4threads,XC7A200TFFG1156-3,3physical+CPUdisabled,
W8/125MHz,2KiBinput/4KiBoutput,cyclicFDB64,8RXcounters. Synth7251LUT/17009FF/
8BRAM36/0DSP;route6308LUT/16213FF/7BRAM36/0DSP,3GTP/19BUFG/6PLL/0MMCM.
This is the whole three-port diagnostic subsystem, not a full11+CPU/quadSoC result.
Clock19/32BUFG and6/10PLL require separate integration allocation. Raw measured
reports and19 verified artifact hashes: evidence/panel3-switch-reject-v1-2026-10-23.

## 2026-10-23 — measured three-panel KD04 diagnostics

Vivado2025.2,Dell4threads,XC7A200TFFG1156-3,baselinecda911d; frozen225input
digestad69f391d54efbe847b4e7cd97bcb75cf4513810b7e731e30cd914200adb80de.
3physical1000BASE-X withPCS/GTP/MAC/fabric/KD04,CPUdisabled,W8,2KiB/4KiB,64FDB.
Synthesis7488LUT/18004FF/8BRAM36; route6542LUT/17208FF/7BRAM36/0DSP,
3GTP/19BUFG/6PLL/0MMCM. LUT/FF/BRAM below50%;clockresources require separate
integration budget. Compared with KD03 route6308LUT/16213FF/7BRAM36, this
candidate adds234LUT/995FF/0BRAM36. No full11/quadSoC extrapolation.
[Reports and hash provenance](evidence/panel3-switch-firstfault-v1-2026-10-23/README.md).
CDC endpoint review remains pending; resource fit alone is not signoff.

2026-10-23 KD04 follow-up: exact routed CDC review nowPASS for6reset cones and
18reset/status endpoints, pinned to source digestad69f391...adb80de and actual
route checkpoint; original raw findings retained.36structural rows,positive and
6negative proof controlsPASS. `qualify_panel_candidate.py` returns
PASS_OFFLINE_REPORTS_ONLY with0blockingDRC, internal timing/GrayboundsPASS.
Bitgen launched separately with routeSHA d6898b3a...f5c89e23 and finalDRCgate.
No hardware test or physical-loss fix claimed.

Synthesis follow-up2026-10-24: actualVivado2025.2XC7A200TFFG1156-3,3SFP/CPUdisabled/
W8/4KiBingress4KiBegress/KD04,frozen225source digest21eb9f18...54288e9b.
7524LUT/18060FF/8BRAM36/0DSP,3GTP19BUFG6PLL0MMCM. Compared with2KiB
synthesis7488/18004/8, delta+36LUT/+56FF/+0BRAM36. Route/timing/CDCpending;
not full11/quadSoC or hardware acceptance. No resource estimate presented as measured.

## 2026-10-24 — measured routed4KiB candidate

Vivado2025.2,Dell4threads,XC7A200TFFG1156-3,3SFP/CPUdisabled/W8/KD04,
frozen225inputs digest21eb9f18...54288e9b (baseline5d83883+parameteradapter).
Route6581LUT/17263FF/7BRAM36/0DSP/3GTP/19BUFG/6PLL/0MMCM: versus2KiB
+39LUT/+55FF/+0BRAM36. WNS+.351ns,WHS+.060ns,TNS/THS0;internalunclocked/
unconstrained0,12Graygroupsmaxskew1.090ns/minslack2.910ns.18primaryartifact
hashesmatchDell. Fresh24rowroutedproof closes4resetcones+18status/resetpaths,
positive+7negativecontrolsPASS;originalrawfindingsretained. DRC0blocking;offline
qualifierPASS. [Inputs, report comparisons and preserved review attempts](evidence/panel3-switch-firstfault-ib4-v1-2026-10-24/README.md).
NoHW/full11/quadSoCproof. Bitgenlaunchedwith exactroutepin/finalDRCgate;
retainedactualhardwarestillqualified2KiB. This is an experimental mitigation.

### KD05 three-panel-port diagnostic, 2026-10-24 measured

Vivado2025.2 Dell4threads, XC7A200TFFG1156-3, frozen baselinefe43d1a plus
source_manifest.json digest; three1000BASE-X physical ports + disabled logical
CPU, W8/125MHz,4KiB ingress/egress, learning64FDB, KD05 RX/TX UART. Synth8321LUT/
22552FF/8BRAM36 tiles; post-route7603LUT/22006FF/8BRAM36/0DSP,3GTP,19BUFG,
6PLL/0MMCM. Compared with qualified KD04 4KiB post-route6581/17263/7: +1022LUT,
+4743FF,+1BRAM tile. Full subsystem for3panelports only, not11ports or quadRISC-V.
Raw routed timing WNS+.756ns/WHS+.081ns; exact CDC review pending. Reports
and remote/local hash verification: evidence/panel3-switch-rxtx-ib4-v1-2026-10-24.
Wall142.09s synth,203.18s implementation; same job, not a machine comparison.

### KD07 three-panel-port diagnostics, 2026-10-24 measured

Vivado2025.2 Dell4threads,XC7A200TFFG1156-3,baseline819d674 plus frozen manifest
b11f2316a81f8cdeba33c65c657302f731b1af92f43f76424f1a3da9aa2ff34f.
3physical1000BASE-X+disabledCPU,W8/125MHz,4KiBingress/egress,64FDB,KD07RX/TX/
progressCSR/UART. Post-route22027LUT16.46%,49736FF18.59%,8BRAM36tiles2.19%,
0DSP,3GTP,19/32BUFG,6/10PLL,0MMCM. KD06post-route12971LUT/29230FF/8BRAMtiles:
KD07 adds9056LUT/20506FF with unchanged packet BRAM. This is measured diagnostic
cost for3ports; not full11-port or combinedSoC fit. Clock resources separately
constrained. Wall192.49s synthesis/451.93s implementation, not controlled host
benchmark. Reports/checkpoint hashes verified; exact CDC review pending.
Evidence: evidence/panel3-switch-progress-ib4-v1-2026-10-24.

2026-10-25 KD08 diagnostic panel, frozen babd7b9/digest9dbe5b5b...619e722, Vivado2025.2/Dell4threads/XC7A200TFFG1156-3/3SFP+disabledCPU/W8/4KiB: measured synthesis33220LUT(24.68%),69846FF(25.95%),12BRAMtiles(3.29%),3GTP/19BUFG/6PLL. Launcher synthesis226.79s. Implementation still running at checkpoint; no routed/timing/full11/SoC success claim. See evidence/panel3-switch-trace-p0-ib4-v1-2026-10-25.

KD08 same frozen configuration COMPLETE: routed32438LUT(24.10%device total),69796FF(25.93%device total),12BRAMtiles(3.29%),0DSP,3GTP,19BUFG,6PLL. Vivado available-resource percentages24.24%/26.08% include prohibited sites. Route515.85s, synth+route742.64s on Dell4threads. New BRAM async-control warnings and exactCDC review pending; no full11/SoC/HW proof.

2026-10-25 KD08 RAMfixv2, revision422bac1/source20e6176c...1931df, Vivado2025.2 Dell4threads XC7A200TFFG1156-3/3SFP+CPUdisabled/W8/4KiB: route32771LUT/70198FF/12BRAMtiles,19BUFG/6PLL/3GTP;WNS+.137ns/WHS+.008ns,TNS/THS0,14Graygroupsmaxskew0.906ns/minslack3.094ns. Synth211.81s/route509.51s. REQP1839=0,RAMcontrolauditPASS; fullCDCqualificationpending,noHW/full11/SoCproof. Evidence panel3-switch-trace-p0-ib4-v2-2026-10-25.

### RX spacing prototype component only —2026-10-25

Vivado2025.2 synthesis on Dell, xc7a200tffg1156-3, one standalone monitor at
1526 raw bytes/64-bit intervals:288LUT,789FF,0BRAM/DSP/BUFG/MMCM/PLL. Source baseline
2097f41 plus exact pinned prototype in evidence/rx-spacing-synth-v1-2026-10-25.
No CSR/mailbox, full-port/subsystem integration, place/route or clock/CDC signoff.
These measured component numbers cannot establish the complete switch50% budget
or its integration with the quad-RISC-V. OOC timing report is an unplaced estimate.

### Guarded RX spacing paired logical integration —2026-10-25

Vivado2025.2,4threads,Dell,xc7a200tffg1156-3; source db00fd6 plus frozen hashes
in rx-spacing-logic-synth-v2-2026-10-25/inputs.json. P3/W8/4KiB ingress+egress,
CPU initially masked but interfaces exposed, prior diagnostics+trace0 enabled.
OOC/hierarchy preserved: OFF12567LUT/30250FF/12BRAM36tiles/0DSP;
ON16619LUT/39916FF/12BRAM36tiles/0DSP. Measured delta4052LUT/9666FF/0BRAM/DSP.
Initial unguardedON15980LUT/39280FF was superseded after reset-domain review.
Guarded monitor subhierarchies each measure501LUT/1001FF in this configuration.
These are logical integration synthesis results, not a PCS/GTP/full-board cost,
50% subsystem compliance, routing/timing result or quad-RISC-V fit measurement.

2026-10-25 optional KD09 whole3SFP diagnostic candidate, source-equivalent panel
revision898740a (baseline3c081ec+exact manifest pins), source digestcd6cbec9...926e97,
Vivado2025.2 on Dell/4threads, xc7a200tffg1156-3,3physical1000BASE-X plus disabled
logicalCPU,W8/125MHz/4KiB ingress+egress,learning64FDB,trace0+DEV9RXspacing/UART9:

| Stage | LUT | FF | BRAM36tiles | DSP | GTP | BUFG | PLL | MMCM |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Synthesis |50482|97269|12|0|3|19|6|0|
| Implementation |49637|97446|12|0|3|19|6|0|

Measured routed resource use36.88%LUT/36.20%FF/3.29%BRAM of device totals; Vivado
shows37.10%/36.41% of available resources after800LUT/1600FFprohibited exclusions.
Clocks reviewed separately19/32BUFG,6/10PLL,0/10MMCM. Timing+.077nssetup/+.028nshold.
Not full11/12ports, enabledCPU or quad-RISC-V fit; not a resource estimate. Raw
CDC/reset/trace RAM/harness qualification stillpending; no hardware deployment.
Evidence evidence/panel3-kd09-rxspacing-v1-2026-10-25/routed_metrics.json and raw
reports/source_manifest.json. Complete source pins distinguish this optional
diagnostic image from the retained KD08 and minimal production variants.
