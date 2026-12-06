# Timing report

Version `prototype-v0.1-development`, Vivado2025.2, **xc7a200tffg1156-3**.
Selected deployment: 11 physical ports + 1 logical CPU port, sys125MHz.
**Current internal setup/hold: PASS. Product timing/CDC acceptance: OPEN.**

## Current RXER-v1 implementation — 2026-10-20

The changed PHY-error integrity logic is independently implemented on the same
part with11 physical ports plus CPU. Earlier CDC-v3 slack is not reused.

| Mode | WNS ns | TNS ns | WHS ns | THS ns | Unclocked / internal unconstrained |
|---|---|---|---|---|---|
| [Learning](evidence/full-11-rxer-v1-learning-real/route_timing.rpt) | 0.258 | 0 | 0.061 | 0 | 0 / 0 |
| [FLOOD_ONLY](evidence/full-11-rxer-v1-flood-real/route_timing.rpt) | 0.472 | 0 | 0.049 | 0 | 0 / 0 |

Both pass the routed sys BUFG/core-wiring audit,5ns independent-domain datapath
bounds and4ns Gray-skew bounds. Of48 Gray groups,44 are asynchronous and4 are
redundant safely timed CPU constraints. Worst skew is0.943ns learning and1.118ns
flood, with zero unexpected ignored live exceptions. The48/47 reset-chain
placement findings remain solely stages7→8. Raw CDC retains88 reviewed Critical
reset/fanout findings per mode, no waivers and no newly unreviewed endpoints.

Actual reports: [learning audit](evidence/full-11-rxer-v1-learning-real/cdc_physical.json),
[flood audit](evidence/full-11-rxer-v1-flood-real/cdc_physical.json),
[source integrity](evidence/rxer-source-integrity.json).
No post-route optimization is required. These are internal prototype checks;
final platform I/O/startup/DRC and hardware CDC qualification remain open.

## Previous CDC-v3 complete prototype

These earlier source snapshots are `11-cdc-v3-*`. They include real PCS/GTP, physical
framing, CPU stream, switching logic, current management and coherent statistics.
An explicit global sys BUFG drives both PHY system logic and switch_system.clk.
The shared core is16bytes at125MHz; physical byte streams are125MHz.

| Configuration | WNS ns | TNS ns | WHS ns | THS ns | Unclocked / unconstrained internal endpoints |
|---|---|---|---|---|---|
| [Learning](evidence/full-11-cdc-v3-learning-real/route_timing.rpt) | 0.558 | 0 | 0.048 | 0 | 0 / 0 |
| [FLOOD_ONLY](evidence/full-11-cdc-v3-flood-real/route_timing.rpt) | 0.565 | 0 | 0.039 | 0 | 0 / 0 |

Both complete synthesis and place/route. No post-route optimization is required.
Integrity of those earlier snapshots is recorded:
[learning manifest](evidence/full-11-cdc-v3-learning-real/source_manifest.json),
[flood manifest](evidence/full-11-cdc-v3-flood-real/source_manifest.json),
[snapshot hash check](evidence/cdc-v3-snapshot-integrity.json).

## Previous CDC-v3 physical bounds

GTP RXOUTCLK/TXOUTCLK are explicit62.5MHz roots; clock managers derive user
clocks. System/reference clocks are125MHz. Equal nominal frequencies do not
make independent trees synchronous. No asynchronous clock groups or blanket
false paths suppress their required physical bounds in this revision.

| Mode | Gray groups | Bound ns | Worst skew ns | Minimum skew slack ns | Unexpected ignored live exceptions |
|---|---|---|---|---|---|
| [Learning](evidence/full-11-cdc-v3-learning-real/cdc_physical.json) | 48 | 4 | 0.881 | 3.119 | 0 |
| [FLOOD_ONLY](evidence/full-11-cdc-v3-flood-real/cdc_physical.json) | 48 | 4 | 0.909 | 3.091 | 0 |

Of the48 Gray groups,44 cross independent domains and4 are synchronous CPU
queues. Vivado reports TIMING-33 on the redundant CPU skew constraints; their
normal synchronous setup/hold checks pass. The48/47 PDRC-190 findings are solely
late reset-chain stages7→8 spilling across slices, not initial sampling pairs.
These exact categories are checked and retained; no zero-warning claim is made.

Independent-tree datapaths are bounded at5ns. No overridden live exception is
accepted; nonexistent clock-pair paths are recorded separately. The generated
wiring checker and routed checker both pass the actual sys BUFG/core connection.
Merely checking a buffer exists would not detect the earlier raw-clock bypass.

Raw detailed CDC findings remain present, including77 reset-assertion OR paths
and11 refresh launch-fanout paths marked Critical by Vivado. All non-info
endpoints match individually reviewed structure classes; no tool waivers are
applied. See [CDC_REVIEW.md](CDC_REVIEW.md) and per-build cdc_review.json.
Endpoint review plus positive timing is digital prototype evidence, not numeric
MTBF, analog CDR or hardware reset/startup qualification.

## Acceptance limits

Temporary logical CPU/Wishbone/sys/reset boundary I/O lacks final input/output
delays and a board-safe pinout. NSTD/UCIO are retained; no bitstream is generated.
Clock startup, analog/media behavior and external reset pulse-width compliance
remain unqualified. No required synchronous core path is false-pathed and no
CLOCK_DEDICATED_ROUTE waiver is used. Platform integration must re-run timing,
CDC, boundary constraints and DRC against the actual final topology.

Previous `11-global-*` routes measured learning WNS+.249/WHS+.043ns and flood
+.146/+.038ns before these CDC repairs. They used broader asynchronous exceptions
and did not establish physical CDC bounds. V1/V2 repair attempts and intentionally
stopped runs are described in [build history](evidence/CDC_BUILD_HISTORY.md).
Do not combine their timing or utilization with current-source results.

## Mandatory Stage0 comparison

Version `stage0-benchmark-v1`, same Vivado/part,125MHz. These are fabric-only OOC
measurements, preceding prototype implementation.

| Fabric | WNS ns | TNS ns | WHS ns |
|---|---|---|---|
| SatCat5,13 ports,128-bit shared core | 0.480 | 0 | 0.057 |
| mcjtag CRC repair,16 active slots | -0.963 | -256.479 | 0.054 |
| Corundum VOQ,13 ports,8-bit ports | 2.436 | 0 | 0.089 |
| AXI RAM switch,13 ports,SPEEDUP16 | 0.568 | 0 | 0.061 |

## Historical failures retained

- Four-port preliminary positive timing omitted the scalar reference clock;
  2140 registers were unclocked and4592 endpoints unconstrained. Corrected
  recheck gives WNS -3.115 / WHS -0.351ns. It is not a pass.
- All-regional twelve-port RX clock placement failed; hybrid regional/global
  clocking resolved placement without a dedicated-route waiver.
- `11-verified-learning-real` routed with no explicit sys BUFG: WNS -1.471 /
  WHS +0.059ns. Methodology CKLD-2 identifies the directly I/O-driven clock.
- `11-sysbufg-*` buffered PHY system logic but still bypassed the buffer at the
  VHDL core. Learning WNS -18.106 / WHS -17.407ns. That topology is superseded
  by `11-global-*`; its reports are not current qualification.
- Earlier post-route optimization and FLOOD_ONLY routing attempts stopped after
  discovery of the clock topology defect remain INCOMPLETE, never PASS.

All historical resource/timing rows, including earlier internally positive
snapshots with different sources, remain in evidence/subsystem-summary.json.
Do not combine their slack or utilization with the current source version.

RX diagnostics v1 learning route2026-10-20: Vivado2025.2,xc7a200tffg1156-3,
11physical1000BASE-X+CPU,W16,source digest
f5cb4b9c2f851f4f7b15655e84f4566446ee88b363e2db89c27adc69e1c4560c.
Raw placed_route_timing.rpt reports WNS+0.203ns,WHS+0.028ns,TNS/THS0,
no_clock0 and unconstrained_internal_endpoints0. All specified timing constraints
are met. Routed CDC,Gray skew,ignored-exception and methodology audit is still
running at this checkpoint; raw timing PASS is not a full physical CDC PASS.
Temporary-boundary NSTD-1/UCIO-1 critical warnings remain. No board-safe top or
bitstream release is claimed; missing board I/O delays remain outside this
internal timed-prototype result. Flood result remains pending.

RXDIAG-v1 FLOOD_ONLY full11physical+CPU,W16,Vivado2025.2,xc7a200tffg1156-3,
source5397410ee882343675ee7de6ead74e7bc5ccbacfa497b85347b7813c969d4553:
route WNS+.096ns,WHS+.049ns,TNS/THS0. Raw place/route result is measured;
routed CDC/skew/exceptions/methodology review is still running. Learning routed
physical checks are now PASS, including48Gray groups and max skew1.040ns.
Both remain internal timed prototypes with temporary boundary constraints.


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

## Reset-fixed full11 FLOOD_ONLY — 2026-10-21

Vivado2025.2/XC7A200TFFG1156-3,11physical+CPU, exact source in
[evidence](evidence/macreset-v2-flood-qualification.json).
Routed WNS+0.569ns/WHS+0.051ns,TNS/THS0; no unclocked or unconstrained internal
endpoints. All48Gray groups reviewed, maximum skew0.838ns versus4ns bound;
no unexpected ignored live exceptions. Raw CDC findings remain in the report,
with endpoint-specific review. Internal implementation PASS only; temporary
boundary I/O and absent complete board/SoC implementation remain open.

### 2026-10-23 cyclic FDB policy revision: TIMING_NOT_RUN

The new explicit TCAM_REPL_WRAP mapping is functionally validated but has no new
post-route timing result. Earlier timing passes apply only to their pinned older
sources/bitstreams. Rebuild and verify all required paths before hardware load.

### 2026-10-23 cyclic FDB, routed three-SFP subsystem — PASS offline

Vivado2025.2,Dell4threads,xc7a200tffg1156-3,revision ae79f9c;3 physical1000BASE-X
PCS/GTP+telemetry,CPUdisabled,W8 core125MHz,2KiB ingress. WNS+0.114ns,WHS+0.075ns,
TNS/THS0; no_clock0,unconstrained_internal_endpoints0. Twelve asynchronous Gray
groups,max skew1.049ns,min skew slack2.951ns; no unexpected ignored exceptions.
Existing endpoint-specific CDC review passes, including24 late reset-chain slice
spills. DRC noError/CriticalWarning; retained warning RTSTAT-10 lists102 nets with
no routable loads (unused configuration bits), plus REQP-181 advisory. Raw reports
are retained, no severity changes/waivers introduced. Offline qualification PASS.

This validates required timing within the constrained three-port candidate;
not full11+CPU, SoC, analog clock performance or physical board signoff. No
bitstream emitted/programmed. Nineteen artifact hashes verified against Dell.
[Raw timing/CDC/DRC and qualification](evidence/panel3-switch-wrap-v2-2026-10-23/offline_qualification.json).

### 2026-10-23 cyclic FDB full11+CPU — internal implementation PASS

Revision81b6467,Vivado2025.2,Dell4threads,xc7a200tffg1156-3;11physical+logicalCPU,
W16 sys125MHz,2KiB ingress/4KiB egress. WNS+0.336ns,WHS+0.043ns,TNS/THS0;
pulse-width WPWS+2ns/TPWS0/failing endpoints0;no_clock0/internal unconstrained0.
Routing-error nets0.48 Gray groups:44async+4 synchronousCPU;worst skew0.882ns,
minimum skew slack3.118ns,no unexpected ignored exceptions.64 late reset-chain
slice spills are checked stages7→8. Routed global sys BUFG/raw-fanout checks PASS.

Initial classifier retained3 UNREVIEWED Critical reset paths. Read-only routed
inspection confirms exact port2 RX nine-stage FDPE/INIT1/ASYNC_REG chain,
source fanin rst,admin/link/watchdog reset-only cones,and destination-local
synchronized release on sys_clk. Exact3-endpoint review bound to routeDCP/rawCDC/
audit-table hashes PASS; initial failed ledger retained. No broad classifier
exception,tool waiver or constraint change. Seven reviewer controls PASS.

This is **internal prototype acceptance,not board signoff**.70 inputs/45 outputs
lack final IO delays;raw NSTD-1/UCIO-1 Critical Warnings and CFGBVS-1 warning remain.
No full11 bitstream is generated. The four-core SoC is absent;final boundary,
startup/analog CDC,board and SoC validation remain open.21 build and3 reset-audit
remote/local hashes match. All own build/audit jobs completed,locks released.
[Qualification](evidence/full11-wrap-v1-2026-10-23/internal_qualification.json),
[exact reset structural proof](evidence/full11-wrap-v1-2026-10-23/reset_fanout_proof.json).

2026-10-23 — KD03 three-port diagnostic, sourcec2b93d0/manifest93575e47...06fb9,
Vivado2025.2 Dell4threads,XC7A200TFFG1156-3,W8/125MHz,CPUdisabled: routedWNS+0.380ns,
WHS+0.055ns,TNS/THS0,pulse-widthPASS,internalunclocked/unconstrained0. TwelveGray
skewgroupsPASS,max0.954ns,minslack3.046ns. Exact CDC ledger reviewed18fanout+8reset
endpoints with routed FDPE chain/cone proof; original findings retained. DRC0error/
critical,2warning/advisory findings retained. No bitstream/board/full11/SoC signoff.
See evidence/panel3-switch-reject-v1-2026-10-23/build_state.json and rawreports.

## 2026-10-23 — routed three-SFP KD04 candidate

Vivado2025.2,Dell4threads,XC7A200TFFG1156-3,cda911d/frozen digestad69f391...adb80de,
3physical/CPUdisabled/W8. WNS+0.447ns,WHS+0.079ns,TNS/THS0,pulsewidth+2.286ns.
Internal no_clock/unconstrained endpoints0;12Graygroups,maxskew1.462ns within4ns,
minimumskewslack2.538ns;unexpectedignoredexceptions0.18remoteartifacthashes match.
CDC24reset/status endpoints still require exact candidate review. No bitstream
or hardware qualification. [Raw reports](evidence/panel3-switch-firstfault-v1-2026-10-23/README.md).

2026-10-23 KD04 follow-up: exact routed CDC review nowPASS for6reset cones and
18reset/status endpoints, pinned to source digestad69f391...adb80de and actual
route checkpoint; original raw findings retained.36structural rows,positive and
6negative proof controlsPASS. `qualify_panel_candidate.py` returns
PASS_OFFLINE_REPORTS_ONLY with0blockingDRC, internal timing/GrayboundsPASS.
Bitgen launched separately with routeSHA d6898b3a...f5c89e23 and finalDRCgate.
No hardware test or physical-loss fix claimed.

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

2026-10-24 KD05 three-panel W8/4KiB optional subsystem, Vivado2025.2 XC7A200TFFG1156-3, frozen fe43d1a+source_manifest: routed WNS+.756ns, WHS+.081ns, TNS/THS0; no_clock0 and unconstrained_internal_endpoints0. Raw DRC0blocking, RTSTAT-10 warning1/REQP-181 advisory2 retained.19BUFG/6PLL/0MMCM. Exact new-netlist CDC/reset review still pending; no hardware/bitstream qualification. Reports: evidence/panel3-switch-rxtx-ib4-v1-2026-10-24/reports.

2026-10-24 KD05 exact-netlist CDC review complete:14 Gray groups (12asynchronous physical +2same-clock idleCPU output groups), maxskew1.043ns/minslack2.957ns; no unexpected ignored exceptions. Exact4reset cones/18panel reset-status endpoints accounted; TX814clocked cells incl256counters allref125. Positive+8negative controls PASS. Generic prior checker countFAIL retained, candidate checker pins source digest and exactCPU endpoints; constraints unchanged. Raw CDC findings remain available; no hardware/MTBF signoff. Evidence cdc-audit-v2 and reports/cdc_physical.json.

2026-10-24 KD07 three-panel candidate, Vivado2025.2/Dell4threads,
XC7A200TFFG1156-3,baseline819d674+source_digestb11f2316...a2ff34f,
3SFP+disabledCPU/W8/125MHz/4KiB. Route WNS+.155ns,WHS+.057ns,TNS/THS0,
no_clock0,internalunconstrained0;14Graygroups12async+2idleCPU maxskew3.031ns,
minslack.969ns at4ns bound;no unexpected ignored exceptions.19BUFG/6PLL.
Raw CDC1557unreviewed(1536newprogresspayload+21reset/status), route-pinned
read-only audit queued on Dell common lock. No bitstream/HW/MTBFsignoff.
Evidence: evidence/panel3-switch-progress-ib4-v1-2026-10-24/reports.

2026-10-24 KD07 offline gate review complete for route397b709c...b4662:
1536payload bit graph/3072CE equations/21reset-status paths/1737monitor reset
cones checked, with negative controls. Hash/physical-bounds combined qualifier
PASS; raw CDC findings retained. Final bitstream/DRC generation launched,
not yet hardware or analogMTBF signoff. See panel3-switch-progress evidence.

2026-10-25 KD08 panel3/CPUdisabled/W8/4KiB/tracep0, frozen babd7b9 digest9dbe5b5b...619e722, Vivado2025.2 Dell4threads XC7A200TFFG1156-3: routed WNS+.096ns,WHS+.019ns,TNS/THS0,no_clock0/internalunconstrained0. Route SHA981aa100...25734b3,11primaryartifact local/remote hashesPASS. New REQP-1839 async traceBRAM control warnings/reportlimit20 require expanded review; CDC review incomplete. No HW/bitstream qualification. See panel3-switch-trace-p0-ib4-v1-2026-10-25.

2026-10-25 KD08 RAMfixv2, revision422bac1/source20e6176c...1931df, Vivado2025.2 Dell4threads XC7A200TFFG1156-3/3SFP+CPUdisabled/W8/4KiB: route32771LUT/70198FF/12BRAMtiles,19BUFG/6PLL/3GTP;WNS+.137ns/WHS+.008ns,TNS/THS0,14Graygroupsmaxskew0.906ns/minslack3.094ns. Synth211.81s/route509.51s. REQP1839=0,RAMcontrolauditPASS; fullCDCqualificationpending,noHW/full11/SoCproof. Evidence panel3-switch-trace-p0-ib4-v2-2026-10-25.

### RX spacing guard qualification —2026-10-25

Paired OOC logic synthesis completed; no new routed timing result. Root clocks
are declared125MHz for SYS and3RX/3TX, with existing5ns cross-clock max-datapath
and4ns Gray skew bounds over16groups. No clock groups/waivers added. Raw CDC
baseline21Critical,ON24Critical (3new mailbox reset paths) remains pending full
physical review. Netlist reset/CE inventory identified original direct pairing
reset influence on2112 retained counter FFs; guarded revision removes it and
verifies all CE startpoints share destination clock/global-history reset, plus
six two-stage ASYNC_REG guard FF connections. This structural check and finite
simulation do not establish physical metastability/MTBF/glitch or full-board
timing success. Actual PHY reset tap/UART/complete platform implementation remain
pending; hardware KD08 stays unchanged. Evidence rx-spacing-logic-synth-v2-2026-10-25.

2026-10-25 KD09 whole3SFP candidate, xc7a200tffg1156-3, Vivado2025.2/Dell4threads,
panel revision898740a equivalent to baseline3c081ec+manifest source digest
cd6cbec9bb6aea2682f8c79db5f610d154a4b6741c2b13239b4de5e924926e97.3x1000BASE-X,
logicalCPUdisabled,W8/125MHz,4KiB buffers,learning+trace0+RXspacing/UART9.
Final routed WNS+.077ns,WHS+.028ns,TNS/THS0,0failed nets/no_clock0/internal
unconstrained0.14Graygroups maxskew.990ns/minslack3.010ns under4nsbound;
5ns asynchronous max-datapath bounds retained, no blanket clock-group waiver.
26same late reset-chain stage7->8 placement findings and2same-clock idleCPUskew
findings retain exact-structure review. This passes internal routed bounds only.
Raw CDC10Critical27/CDC11Critical17 and allwarnings retained; exact reset/mailbox/
traceRAM controls and hardware review remain separate. Read-only exact routeDCP
46ae15eb...1a5afb2 inventory verifies2112retained counterFF CEs same clock/global
history reset and6guard stages, no direct pr1CE. Not analog MTBF/glitch signoff.
Evidence panel3-kd09-rxspacing-v1-2026-10-25/reports/kd09_physical_bounds.json,
routed_counter_reset_audit.json and rawreports. No bitstream/hardware change.

2026-10-25 follow-up on exact KD09 route46ae15eb...1a5afb2, xc7a200tffg1156-3/
Vivado2025.2 Dell4threads/source898740a/3SFP+disabledCPU/W8/4KiB: new reset/CDC
endpoint review PASS intended digital functions/fanout,6reset roots/9LUTs/
18FDPE preset sinks/108truth assignments.2124new DEV9 CDC15 paths exactly708held
bits perport to corresponding destination registers with existing max-delay
constraints. Trace RAM gate PASS4RAMB36/84WE,EN,RST,ADDRstartpoint rows/
0async-reset FF controls/0REQP1839. Raw warnings unchanged. Six native statistics
bit-representative changes19->39 independently match54input functions across
18selected FFs/clock/init/leaf metadata in exact KD08/KD09 DCPs; local conditional
proof, not whole-chip formal equivalence or analog MTBF/glitch signoff. Evidence
panel3-kd09-rxspacing-v1-2026-10-25/{cdc_reset_review,native_stats_alias_review}.json.
Host capture/harness and final bitgen DRC remain; no bitstream/hardware change.

## KD09 final bitstream — 2026-10-26

Exact routed checkpoint `46ae15eb6e016316ded997fddfc59e7d600159b3e10a1c9f3465cb6791a5afb2`, XC7A200TFFG1156-3, source equivalent898740a/route6a54856, 3SFP/W8/125MHz/4KiB/CPUdisabled/trace0+DEV9+UART9. Dell Vivado2025.2 final bitstream checks: zero errors/critical warnings; RTSTAT-10 warning1, REQP-181 advisory2 retained. Bitgen wall79.16s, no synthesis/route rerun or cross-machine benchmark. Prior routed WNS+.077ns/WHS+.028ns unchanged. [Evidence](evidence/panel3-kd09-bitstream-v1-2026-10-26/result.json). Not programmed or hardware-qualified.
