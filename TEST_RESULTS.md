# Test results — updated2026-10-20

Version `prototype-v0.1-development`, dependency revisions in sources.lock.json.
**Product acceptance: NOT_PASSED. Physical hardware: NOT_RUN.**
Selected deployment is 11 physical ports (8 DIOT + SFP0..2) plus internal CPU.
No external Linux/ESPHome project or board state was changed.

## Current PHY-error repair regressions

Revision RXER-v1;GHDL4.1.0 LLVM. All5 groups pass, with exact source hashes in
[manifest](evidence/rxer-test-manifest.json) and [results](evidence/rxer-test-results.json).
The prior valid-FCS PHY-error frame leak is reproduced independently:
[before](evidence/rx-error-before.log), [review](RX_ERROR_REVIEW.md).

| Check | Result | Evidence |
|---|---|---|
| Frame checker abort at widths1,2,4,8,16,64 bytes,12 frames each | PASS: exact bytes,first/middle/last abort,consecutive recovery,idle/write-gap error,CRC,1518B,partial word,reset | [log](evidence/frame-abort-unit.log) |
| Learning2+CPU with independent clocks | PASS at51237ns:8 PHY error locations,minimum-IFG recovery,rejected source not learned,idle error,reset while DV asserted | [log](evidence/rx-error-after-2-learning-final.log) |
| FLOOD_ONLY2+CPU with independent clocks | PASS at51237ns:rejection and recovery;no FDB in this mode | [log](evidence/rx-error-after-2-flood-final.log) |
| Learning11+CPU with independent clocks | PASS at49453ns:all physical egresses and CPU byte/length checked,same negative/recovery scenarios | [log](evidence/rx-error-after-11-learning-final.log) |
| Existing asynchronous directed2+CPU on changed HDL | PASS at160013ns,including maximum frames,CPU/masks/link-down and stopped-RX reset/restart | [log](evidence/rxer-async-2-learning.log) |

The fault runner allows only the exact expected severity-error PHY diagnostic;
all other error-level reports/assertions fail. Integrity assertions remain
active. The new tests are digital RTL tests, not physical media/CDR checks.
Older256-frame load runs and the full11-port general CDC suite below retain
prior-source qualification; they are not silently represented as rerun here.

## CDC repair regressions

GHDL4.1.0 LLVM; current test sources/hashes are in
[evidence/cdc-test-manifest.json](evidence/cdc-test-manifest.json).
Old baseline tests below retain their original source qualification; new CDC
results must not be substituted silently for every historical configuration.

| Check | Result | Evidence |
|---|---|---|
| Gray encoding/full/address identities, all states at depths2..128 | PASS, exhaustive finite arithmetic check | [log](evidence/cdc-gray-encoding.log) |
| Extended Gray descriptor FIFO depths2,4,8,16,32,64,128 | PASS: independent clocks, full/drain, both stopped-clock resets, exact sequence/no replay | [log](evidence/cdc-fifo-all-depths.log) |
| Local reset release, HOLD_MIN0 and7 | PASS: asynchronous assertion, short low gaps, stopped clock and exact release edges | [log](evidence/cdc-reset-regression.log) |
| Held-data snapshot mailbox | PASS: changing bundles, independent clocks, stopped source/destination and reset | [log](evidence/cdc-snapshot-regression.log) |
| Actual RX/TX/broadcast frame/byte interval snapshot | PASS:10RX/8TX frames,600RX/512TX bytes, independent clocks and next interval zero | [log](evidence/cdc-statistics-snapshot.log) |
| Packet FIFO watchdog | PASS: stalled packet, stopped RX, flush, local output-reset release and exact recovery | [log](evidence/cdc-watchdog-regression.log) |
| Statistics packet-error routing | PASS after mailbox integration | [log](evidence/cdc-statistics-regression.log) |
| Final learning2+CPU, independent RX/TX clocks, stopped RX/reset/recovery | PASS at160013ns | [log](evidence/cdc-v3-async-directed-2.log) |
| Final learning11+CPU, independent RX/TX clocks, stopped RX/reset/recovery | PASS at154773ns | [log](evidence/cdc-v3-async-directed-11.log) |
| Final FLOOD_ONLY2+CPU, same unrelated-clock scenarios | PASS at141037ns | [log](evidence/cdc-v3-async-flood-2.log) |
| Final learning11+CPU,32 min-size frames per ingress then many-to-one and recovery | PASS at190357ns:18/200 congested deliveries,182 exact overflow counts, clean32-frame recovery per ingress | [log](evidence/cdc-v3-traffic-11.log) |

All10 final regression groups reach their explicit completion markers:
[machine-readable results](evidence/cdc-test-results.json).

The asynchronous directed full-system tests add independent per-port RX
(±100ppm) and TX (±200ppm) clocks. The separate32-frame congestion/recovery run
uses common125MHz clocks; unlike the earlier256-frame baseline it does not
execute the long steady-rate measurement assertion (requires128+ frames).
These scopes are intentionally distinguished.
They use the separately validated fast SelectRAM model; FIFO/reset/mailbox unit
tests use the normal library with installed UNISIM where applicable. Physical
metastability, reset pulse-width compliance and CDR are not simulated.

## Completed baseline prototype regressions

| Check | Result | Evidence |
|---|---|---|
| Wishbone Classic read/write, reset, timeout and STB held through ERR | PASS | [log](evidence/register-interface-test.log) |
| Fast SelectRAM against installed UNISIM, 14 configurations, 512 writes each | PASS | [log](evidence/memory-model-test.log) |
| Statistics packet-error source and independent-clock snapshot clearing | PASS after reproduced upstream fixes | [log](evidence/statistics-after-patch.log) |
| TCAM duplicate-key metadata update and continuous-VALID burst | PASS after two reproduced upstream fixes; one-hot assertions retained | [log](evidence/tcam-burst-after-tag-fix.log) |
| Learning directed 12+CPU, host MAC moving to CPU, masks and concurrent ingress | PASS | [log](evidence/learning-host-final-12.log) |
| Learning directed 11+CPU | PASS | [log](evidence/learning-directed-final-11.log) |
| FLOOD_ONLY directed 11+CPU | PASS | [log](evidence/flood-directed-final-11.log) |
| FLOOD_ONLY directed 2/4/8/12+CPU | PASS | [log](evidence/flood-directed-regression.log) |
| Learned concurrent 12-port pairs, 256 minimum-size frames per ingress at minimum IFG | PASS: each output spans exactly 18816 cycles between frames 32 and 256 | [log](evidence/learning-sustained-traffic-12.log) |
| Many-to-one, 12 physical ports, blocked output then drain/recovery | PASS: 220 offered, 18 received, 202 exact overflow counts | [same run](evidence/learning-sustained-traffic-12.log) |
| FLOOD_ONLY blocked output, 2 and 12 physical ports | PASS: bounded drops on blocked output, other outputs and CPU intact, recovery | [log](evidence/flood-overload-per-port-scoreboard.log) |
| FLOOD_ONLY blocked CPU and output, 2 and 12 physical ports | PASS: stable VALID/data/LAST under CPU backpressure, 18/20 delivered to each blocked sink and two accounted drops | [log](evidence/flood-stalled-host-regression.log) |
| LiteEth digital BASE-X/status/boundary/PMA tests | PASS, 40 tests | [log](evidence/liteeth-basex-regression.log) |
| Phase-offset directed 2+CPU, W4 | PASS, each physical output scored in its own domain | [log](evidence/phase-offset-directed-2.log) |
| Explicit forced 1000BASE-X, sgmii=False | PASS, 3 tests | [log](evidence/liteeth-forced-basex.log) |
| Selected 11-port permutation, 256 frames per ingress, overflow and recovery | PASS: exact output rate, 18/200 congestion delivery, 182 overflow counts, clean recovery | [log](evidence/learning-sustained-ring-11.log) |

Directed tests compare every egress byte including physical preamble/FCS and
CPU payload/LAST. They cover unicast learning, unknown destination, broadcast,
multicast, bad FCS, minimum/maximum standard frames, CPU ingress and host-directed
egress, simultaneous ingress, administrative disable, link-down recovery and
reset during reception. FLOOD_ONLY also checks forwarding of valid MAC-control
frames. Queues are finite and intentional congestion warnings are expected.

The traffic rate check measures output frame spacing after the initial 32 frames;
checking only eventual counts would allow queueing to conceal insufficient
steady throughput. Even the 256-frame test lasts under a millisecond of model
time: it is evidence for this workload, not a long-duration hardware stress pass.
An eleven-port permutation complements the even-port independent-pair workload.

The baseline frame-path simulations below use GHDL4.1.0 LLVM, synchronous125MHz port/core clocks,
and a simulation-only small SelectRAM model independently compared against real
AMD UNISIM models with independent read/write clocks. Synthesis uses actual
7-series memory primitives. Installed proprietary models are not redistributed.
These tests are neither analog GTP/CDR simulation nor full recovered-clock CDC
qualification. Digital PHY tests do not prove copper-SFP or Realtek compatibility.

## Failures retained and corrected

- Descriptor FIFO wrapped full to apparently empty with the receiver clock
  stopped. Extended Gray pointers repair the reproduced16-written/zero-read
  case. [Before](evidence/cdc-fifo-reset-diagnostic.log),
  [after/all depths](evidence/cdc-fifo-all-depths.log).
- Original upstream mcjtag elaboration fails due to a CRC parameter mismatch;
  Stage0 measurements identify the recorded one-line repair.
- Wishbone timeout retriggered a command while STB was held through ERR; the
  bridge now waits for release. [Before](evidence/register-timeout-before-fix.log).
- Statistics used the wrong packet-error source and unsynchronized TX snapshot
  request. [Before](evidence/statistics-before-patch.log),
  [partial fix](evidence/statistics-packet-only.log).
- TCAM duplicate-key update wrote metadata to the replacement index instead of
  the matched index. A second failure exposed dummy reads tagged as confirmation
  queries during continuous VALID. Both have focused before/after tests.
  [Metadata failure](evidence/tcam-update-before-patch.log),
  [query-tag failure](evidence/tcam-burst-before-tag-fix.log).
- Initial multi-output overload scoreboard reused a packet buffer across outputs;
  separate buffers fixed that testbench. CPU-stall scoreboard was also corrected
  to count handshakes rather than VALID alone. These were testbench failures.
- Upstream long randomized SatCat5 regressions were interrupted without their
  completion marker and remain INCOMPLETE. They are not counted as PASS.

No assertions were disabled to hide TCAM errors. Expected invalid-frame/overflow
warnings are distinguished from failed test assertions.

## Acceptance still open

Timed MAC aging is not implemented. Dedicated wide CRC, FDB hit/miss, link-event
and lifetime drop counters are incomplete; current packed error counters saturate
at 255. VLAN is disabled and untested. More asymmetric loads, broader asynchronous traffic schedules,
long stress, physical forced/AN/link/CDR behavior, Realtek and
RJ45-SFP interoperability, safe platform startup and actual SoC coimplementation
remain open. No board testing from benchmark tops is allowed.

The next physical test fixture is the existing EKF computer and direct PCIe NIC
ports, subject to host baseline qualification. See
[HARDWARE_TEST_PLAN.md](HARDWARE_TEST_PLAN.md).

## Stage0 evidence

The mandatory three-candidate comparison was completed before adapting the
selected core. Local Vivado2025.2 synthesis/OOC route evidence is in
`evidence/benchmark-summary.json`, the survey and resource/timing reports.
SatCat5 internal OOC timing passed; mcjtag failed 125 MHz setup timing; Corundum
and AXI RAM fabrics lack necessary Ethernet forwarding features. Original PCB
and backplane extraction passed as source audits, not physical validation.

Explicit PHY RX_ER rejection with an otherwise correct FCS is not qualified.
The current upstream receive path routes rx_macerr to diagnostics separately
from the frame checker; do not infer guaranteed PHY-error invalidation from the
bad-FCS test. Add a dedicated negative test and establish the discard path before
claiming complete physical-frame validity checking.

## Offline fixture tools — 2026-10-20

No dataplane RTL/generator/constraints changed. Nine standard-library tests pass
for the VLAN isolation/ring planner, real connector indices, tagged-wire/flood
budgets and the EKF collector's upstream PCIe traversal/shared-bridge detection
using temporary synthetic sysfs trees. [Log](evidence/fixture-planning-tests-2026-10-20.log).
Plans are calculations only, not generator/switch/FPGA measurements. Actual host
and switch inventory and a board-safe top remain required for physical tests.

RX diagnostic integration update2026-10-20: actual P2/W4 learning switch counter
fixture PASS at90021ns after management-clock scheduling fix. All output traffic
retains the original byte/FCS/CPU scoreboards. Device4 physical0,physical1,CPU2
bank counts and generations match offered traffic, and physical0 totals survive
administrative disable/re-enable. Log diagnostics-system-counters-2-fixed.log;
source hashes diagnostics-system-fixed-inputs.json. Earlier status6 failure and
before/after connected Wishbone evidence remain retained. This is not a new
11-port load, physical CDC or hardware result.

Actual11-physical+CPU W16 learning diagnostic fixture also PASS at84981ns:
byte-scored frames and exact physical0/1/CPU11 bank readout,including lifetime
retention across admin reset. Log diagnostics-system-counters-11.log. This is a
configuration/forwarding/diagnostic test; it does not saturate11 inputs or prove
all unused bank readouts. A follow-up fixture now checks inactive banks too and
supports both learning/flood expectations; its new results are separate.

RXDIAG-v1 FLOOD_ONLY P2/W4 scored traffic+actual counter readout PASS90021ns,
log diagnostics-system-flood-counters-2.log. The mode-aware fixture preserves
learning-unicast vs flooding egress expectations,with the same native RX counter
expectations. Expanded P11/W16 learning and flood runs now additionally read all
inactive-bank zeros; these new runs are pending and not inferred from the earlier
active-bank-only learning P11 PASS.

Expanded RXDIAG-v1 P11W16 all-bank diagnostic tests PASS for both learning and
FLOOD_ONLY at90669ns. All12 banks are read through Wishbone: active0/1 andCPU11
have exact expected totals,physical2..10 return zero; port0 repeated snapshots
retain totals across administrative disable/re-enable. Logs
 diagnostics-system-all-banks-11-learning.log and
 diagnostics-system-all-banks-11-flood.log; input hashes
 rxdiag-all-banks-test-inputs.json. Existing byte/FCS/CPU scoreboards remain active.
Current-source256frames/input learning load/congestion/recovery and P11 FLOOD
CPU-backpressure overload regressions are now running; no load PASS is claimed.

Current-source RXDIAG-v1 P11W16 FLOOD_ONLY with STALL_CPU1 overload/recovery
PASS95533ns:18received+2dropped of20offered,host18. Raw overflow warnings are
expected and counters/byte/CRC/order/recovery assertions remain enabled. Log
rxdiag-flood-11-overload.log. This is bounded congestion,not unlimited-duration
flood line-rate performance.

Current-source learning256frames/input test has completed all11steady-rate
checks (span18816cycles,target18816cycles each) and the many-to-one congestion
phase (200submitted=18received+182dropped). Its final recovery burst is still
running at this checkpoint; **overall test is not PASS yet**. No hardware wire
rate claim follows from these digital125MHz/84-cycle-spacing checks.

`summarize_rxdiag_tests.py` now produces rxdiag-test-results.json. It requires
both completion sentinel and runner PASS,all12bank indices for expanded tests,
and all11rate checks plus congestion for the load test. Partial logs are
INCOMPLETE_NOT_PASS; assertion/report error/failure or traceback is FAIL. Numeric
phase results may be recorded before overall completion without promoting them.

Final current RXDIAG-v1 learning P11W16/256frames per port load regression
PASS491413ns,including the final post-congestion recovery burst. All11 steady
rate spans are18816cycles,target18816cycles;200many-to-one packets conserve as
18received+182dropped with the existing egress overflow counter matched exactly.
Raw log rxdiag-learning-11-load.log. This is a digital minimum-frame timing and
bounded overload result,not hours of physical traffic. rxdiag-test-results.json
now marks all four current bank/load groups PASS.

Isolated renamed-upstream FDB event exploration PASS W1/4/16/64. Shared-TCAM,
delayed-source and dual-TCAM configurations produce exactly1hit,2misses for six
queries;broadcast,multicast and filtered control destinations produce no hit/miss
counter event. Source-port metadata and40-cycle held output-valid are checked.
This uses TCAM_REPL_WRAP,8entries,three ports and sequential input frames; it
is not yet the production NRU replacement configuration or a saturated FDB test.
Log fdb-events-exploration.log;source hashes fdb-events-inputs.json. Actual switch
FDB counters remain unimplemented; existing implementation reports are unchanged.

FDB-v1 development: whole-switch P2W4 learning and FLOOD_ONLY tests PASS90957ns,
with expected per-source hit/miss totals,capability count2 vs0,and retained RX
bank/byte-scored forwarding assertions. Logs fdb-system-counters-2-learning.log
and fdb-system-counters-2-flood.log. These are new-source results and do not make
previous RXDIAG-v1 implementation reports apply to FDB-v1.

Production PLRU native lookup regression now additionally sends32frames with
no idle input words,requires32exact output masks/results and32new hit events,
and resets an unfinished query before proving learned A is forgotten and no
old event/result leaks. W1/4/16/64 PASS,including shared/delayed-source/dual-TCAM
paths. Log fdb-events-plru-burst-reset.log. This exercises pipeline throughput,
not table-full replacement correctness or elapsed-time MAC aging.


### Physical FTDI initialization — 2026-10-21

Under shared EKF and Kasli leases, direct FTDI interface 2 I2C identified
PCA9539 expanders at 0x74/0x75. Masked, readback-verified TX_DISABLE writes
enabled SFP0–2 and retained SFP3 disabled. Service expander 0x76 and all
other writable bits were preserved; mux restored and bridge disabled on exit.
No FPGA programming, board reset or persistent-memory writes were performed.
All three module EEPROMs identify FS SFP-GE-T rev A, with valid base and
extended checksums. I210 carrier remains absent: module enable alone does
not establish a PCS/GTP link or verify 1000BASE-X versus SGMII compatibility.
Channel cards remain unidentified. In the audited original CAD, IC15 channel6
SDA/SCL have no endpoints beyond IC15 itself; historical diagnostic wiring
must not be assumed on this specimen. Do not infer missing cards from NACK
or change the backplane reset to obtain an inventory. Next: qualify the
FPGA-side backplane-I2C path and board-safe PCS diagnostic offline.
Evidence: [FTDI physical result](evidence/ftdi-sfp-initialization-2026-10-21.json).
Both local leases and SSH session were released; SFP enable state is retained.


### Physical EKF preflight — 2026-10-21

Both local shared leases and remote Kasli lease held. Exact USB1-1 FTDI
channel0 at1MHz: OpenOCD0.12.0 IDCODE0x13636093 matches XC7A200T.
Only TAP initialization/IDCODE scan; no JPROGRAM/JSHUTDOWN, FPGA load,
board reset or persistent writes. DNA/current runtime remain unknown.
Three I210 now report1Gb/s full duplex with autoneg: enp21s0,enp23s0,enp25s0.
This proves copper-PHY carrier only, not host PCS or FPGA switching. Exact
panel-to-NIC permutation remains unverified. Management/Booster untouched.
SSH/remote/local leases released. Evidence: ekf-kasli-preflight-2026-10-21.json.
PanelV3 bitgen9365 completed with0warnings/0errors; qualification.json records
SHA/size and routed result. Image remains offline, not programmed.
Next safe work: determine existing FPGA runtime/restoration identity through
read-only configuration status/passive UART, then bounded diagnostic load
using confirmed board identity and same locks. Do not infer host PCS from
RJ45carrier or overwrite unknown runtime without restoration consideration.


### Three physical PCS links PASS — 2026-10-21

User explicitly authorized FPGA programming. Shared local EKF+board and remote
board leases covered exactUSB1-1 validation, SRAM load and12s UART capture.
OpenOCD0.12.0 returned0, IDCODE0x13636093. Image panel3-diagnostic-v3 SHA
1e0fb838d1be364881a2c8daae3a3075cf859fae2c3d140d897602a113563dbf.
UART interface2 at115200 yielded72bytes/12consecutive packets(seq11..22),
all checksums valid and all link masks7: SFP0,SFP1,SFP2 BASE-X PCS all UP.
I210 enp21s0/23s0/25s0 all retain carrier. This finite test establishes PCS
link admission with installed FS SFP-GE-T, not forwarding/BER/throughput or
long-duration stability. Diagnostic drains RX and emits only idle/AN symbols.
No Flash/OTP/Si configuration or channel-output writes. Diagnostic retained
in SRAM; prior unknown runtime replaced under explicit permission. All leases
andSSH released. Evidence: [physical capture](evidence/panel3-physical-2026-10-21.json).
Next safe work: add RX frame/error counters and finite packet generator/
checker, simulate, implement and validate directed frames before full switching
throughput. Link-loss/recovery and forced-mode tests also remain pending.


Panel3switchV1 has passingP3W4simulation androutedsetup/hold, but FAILED
CDC review (MACreset crossings). It was NOT loaded. V2adds localRX/TX reset
synchronizers andregisteredstartupreset; simulation/reimplementation pending.
This newresetfix requires remeasurement beforecurrentRTL resource/timing claims.


### Physical three-port switching — 2026-10-21

Panel3-switch-v2 SRAMload underEKF/localboard/remoteboardleases,OpenOCDrc0,
IDCODE13636093; SHA262c719c1b9303d333370f4c9c4bf4db475ecc675e7f31d906c2c7d4f5e70764.
Initial24case runFAIL23/24: firstbroadcastfromenp21s0 notseenatotherports.
Do notwaivethis startup loss; causeunresolved (noPCSsnapshotbeforefirstTX).
Aftersettling,fullsecondrunPASS24/24 with exactbytes/egress/copycount:3broadcast,
3unknownunicast,18learnedunicast(all6directedpairs,size60/512/1514withoutFCS).
Not a line-rate,congestion,CRCfaultinjection orBERtest. CAP_NET_RAWthrough
shortsudo session; socket-ownedPROMISC removedonclose,allNICflags0x1003.
NoOSnetworkconfiguration/management/Booster/Flash/OTP/Siwrites.
SwitchV2retainedinSRAM,allleasesandSSHreleased. Results
evidence/panel3-switch-physical-2026-10-21.json plusrawinitial/settledJSON.
V2routedtiming+.798/+.062ns andphysicalCDCpass,maxGrayskew.953ns,12groups.
Next investigatefirstframeafterload viaPCS-qualifiedadmission andrepeatable
startupcaptures; addfinitebursts/simultaneouspairsandcountertelemetry before
performanceclaims. Current11portfrozenbenchmarks predateMACresetfix.


### Finite three-stream hardware bursts — 2026-10-21

The retained panel3-switch-v2 passed six finite burst batches: two cyclic
permutations across all three NICs, at 60, 512 and 1514 bytes excluding FCS.
Each batch sent 32 frames per ingress (96 total); all 576 test frames arrived
on the correct ports, in order and byte-exactly. Three explicit broadcast
priming frames also passed. AF_PACKET reported zero socket drops.

The software generator interleaves three streams; this is not measured
simultaneous full-rate traffic. Host send spans were about 2.7–18.4 ms per
96-frame batch. No 1 Gb/s throughput, congestion or BER claim is made.
The receiver used a recorded 250 ms setup interval and socket-owned promiscuous
membership, removed on close. All NICs finished carrier UP, flags0x1003.
The earlier post-load first-frame loss remains unresolved: no reload occurred
in this test, and explicit priming is part of its scope.

No FPGA load/reset or persistent/clock changes in this window. Local EKF,
local board and remote board leases held throughout traffic/capture; released
after evidence collection. Evidence: [physical bursts](evidence/panel3-burst-physical-2026-10-21.json).
Next: expose coherent RX/drop/CRC counters in board telemetry, then test startup
admission with PCS readiness recorded and prepare a calibrated load generator.


### Physical RX counter telemetry and frames PASS — 2026-10-21

Panel3-switch-v3 loaded toSRAM under localEKF+board andremoteboardleases,
OpenOCDrc0,IDCODE13636093. SHA2ac4433be2086dd64403277bd412a56328aed9254c2fe2d6c902eed96bbe08eb.
KD02 snapshots passed checksum/sequence/generation/validity checks. Initial
capture showedlinkmasks0,0,0,7,7; readinessgate correctly preventedtestTX.
A fresh settled window confirmedall3PCSlinksUP beforethe24framecases, which
allpassed byte/egressvalidation. Before/after snapshots showzero PHY/CRC
causes,finalreverts andFIFOoverflows inall3banks.

CheckedEOF deltas11/36/38 includebackgroundtraffic andsnapshotwindowgaps,
so exact24testframeconservation isnotclaimed. NICstatistics stored separately.
Observed startupPCSdelay isconsistentwith priorfirstframefailureaftera3swait,
butdoesnotproveitscause (differentimage/run). PriorFAIL remainsretained.
NoFlash/OTP/Si/management/Booster/channeloutputwrites. AllNICsfinishcarrierUP
andflags1003; allleases/SSHreleased. V3withKD02retained,nolongeroldV2KD01.
Raw evidence evidence/panel3-v3-physical/ andsummary
evidence/panel3-v3-counter-qualification.json. Next finitebursts withsnapshots,
then calibrate generator beforeclaimingline-rate orcongestionperformance.


### V3 hardware burst and counter conservation — 2026-10-21

The unchanged V3 switch passed576byte-scored burst frames plus3priming
broadcasts. Each physical RX bank advanced checkedEOF by exactly193, matching
192burst frames plus1priming frame per ingress. PHY/CRC causes, finalreverts
andFIFOoverflow deltas remainzero. Allsocketdropszero. No reset/reload or
configuration changes inthiswindow; all3leasesheldandthenreleased.
Evidence: evidence/panel3-v3-burst-qualification.json andrawpanel3-v3-burst/.
This remains software-paced finite traffic,not a1Gb/s qualification.

Readonly inventory finds GCC andkernelpktgen module available onEKF; no
iperf3/DPDK binary. Pktgen wasnot loaded orconfigured. Next prepare bounded
finite-count dedicated-NIC calibration underleases, leaveanypreexistingpktgen
instanceuntouched andrecordNIC/counterdeltas. Avoidcount0/infinitegeneration
orassuming sender-reportedrates equal verifiedforwarding. Officialinterface:
https://docs.kernel.org/networking/pktgen.html .

Started freshfull11learning synthesis forMACresetfixedRTL: new backgroundjob
(label11-macreset-v2-learning-real,input11-macreset-v2-learning), log
evidence/full-11-macreset-v2-learning-synth.log. Next resourcegate androute.
This isremeasurement,not reuseofolderfrozenFDB-v1 numbers fornewresetRTL.


### First bounded kernel pktgen calibration — 2026-10-21

10,000frames of1514bytes at10,000pps, dedicated enp21s0→enp23s0.
Kernelreport:10,000pps,121,120,000bps (frame bytes, Ethernet overhead excluded),
errors0. NICdeltas sourceTX10001 and destinationRX10002 include background.
FPGAcheckedEOFdelta10088/25/26 spans a wider baseline window; allCRC/PHY/
revert/overflowdeltas0. This is a low-rate calibration,not lossless/full-rate
qualification. Exact per-packet receive validation is still required for load.

Two pre-transmit setupfailures retained. Kernel rejected oldHOWTO srcmac
spelling; installed module strings and currentupstreamsample confirm
src_mac/dst_mac. Corrected script, verifiedcleanup after eachattempt.
Source: https://github.com/torvalds/linux/blob/master/samples/pktgen/pktgen_sample01_simple.sh
Only ownfresh pktgen instance wasconfigured; module unloaded aftertest.
NoNICIRQ/ring/offload/managementchanges; V3FPGAunchanged,allleasesreleased.
Evidence pktgen-first-calibration-summary.json andrawpktgen-first-calibration/.
Next boundedhigher-rate tests with receiversequencevalidation andNIC/FPGA
countercrosscheck; do not equate requestedrate orsenderreportwith delivery.

Full11 MACresetfixed learning synthPASS35022LUT/47365FF/24BRAM,11GTP,
22BUFG,7PLL,6MMCM. Route34255RUNNING,log
evidence/full-11-macreset-v2-learning-route.log; next collecttiming,routeaudit
andendpointreview. Previousclassifiersmustcovernewportresets explicitly.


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


### Physical full-duplex sequence tests PASS — 2026-10-21

One ownedpktgen instance configuredtwoCPU/device streams enp21↔23.
10,000frames per direction at10kpps, then100,000perdirection at80kpps,
all1514B. Both runs PASS allsequences/sourceMAC/header/length checks, no
missing/duplicate/reordered/malformedframes orsocketdrops. Zero-expected
PROMISC observerenp25 saw no testframes andcoveredthe entiregeneratorcall.
Generator recordedoverlapping TX intervals (see rawgeneratorreports/summary).
Hostreceiveintervals imply approximately984Mb/s eachdirection inhighcase;
not hardwaretimestampcalibration orlong-durationsaturationproof.

AllFPGA CRC/PHY/revert/overflowdeltaszero; checkedEOF inhighcase100000/19/
100021 includesbackground,notexactall-porttestcounterconservation.
Ownpktgen unloaded, observermembershipclosed, threeNICs carrierUP/flags1003.
NoFPGAreload/reset/NICtuning/persistent/managementchanges. Allleasesreleased.
Evidence pktgen-duplex-summary.json andrawpktgen-duplex-2026-10-21/.
Nextthree-streamcyclicmode(supportedinrunnerbutnotyetHWtested), thenminimum
frames withhost-dropclassification. Low-ratewrongportguardandnear-line-rate
fullduplex nowmeasured; original11physical+CPUtargetnotyetHWqualified.

MACresetfixedfull11FLOOD_ONLY synthesisPASS; route18889RUNNING,log
full-11-macreset-v2-flood-route.log. Next routedCDC/Gray/resourceaudit.

## Three-stream cyclic hardware load — 2026-10-21

Retained panel3-switch-v3, SHA256
`2ac4433be2086dd64403277bd412a56328aed9254c2fe2d6c902eed96bbe08eb`.
All three shared leases covered the EKF run. Three dedicated I210s sent
1514-byte frames in the cycle enp21→23→25→21, without FPGA or NIC tuning.
10,000 frames at 10,000pps per stream PASS: all sequences received, no
socket drops, exact ingress counts, and zero new FPGA errors.

100,000 frames at 80,000pps per stream FAIL. These are requested rates;
this test does not establish calibrated wire rate. The loss decomposition is:

| Receiver | FPGA FIFO overflows on corresponding ingress | Host socket drops | Missing sequences |
|---|---:|---:|---:|
| enp21s0 | 1021 | 50661 | 51682 |
| enp23s0 | 975 | 55979 | 56954 |
| enp25s0 | 1141 | 50610 | 51751 |

In every row, missing equals FPGA overflow plus socket drops, and socket
packet count equals 100,000 minus FPGA overflow. This isolates two loss stages;
it does not establish the root cause of the FPGA backlog. No new PHY/CRC/final
revert events, malformed frames, duplicate or reordered scored sequences.
All three links remain up, NIC flags return to0x1003, owned pktgen is unloaded,
and leases/SSH are released. No reset, programming or persistent writes.

[Structured evidence](evidence/pktgen-cycle-summary.json),
[raw results](evidence/pktgen-cycle-2026-10-21/cycle80k-summary.json).
Next: reproduce sustained three-port/1514-byte traffic in simulation, inspect
arbitration and ingress buffering, and improve the host receiver separately.
Earlier full-duplex pair PASS remains scoped to two simultaneous streams.

## Offline loss investigation — 2026-10-21

Candidate host receiver now uses bounded32-packet nonblocking `recvmmsg`
batches. Source-MAC/tuple/sequence/length checks and socket-drop rejection remain
active; truncated datagrams and poll/receive errors reject the capture.
GCC `-O2 -Wall -Wextra -Werror` and offline scorer plus full/partial/empty
batched-datagram tests PASS. Hardware performance of this candidate is NOT_RUN;
prior hardware results refer to the former receiver.

`make_panel_large_traffic_test.py` derives a3-port cyclic large-frame regression
from the existing traffic scoreboard:1514-byte Ethernet frames plus4-byte FCS,
minimum12-byte IFG,128frames per port, byte/FCS and count checking, congestion
and recovery. Fixtures repeat a32-frame pattern, so this simulation is not a
unique128-ID sequence test. W4/W8 comparison runs use the prepared GHDL library;
results and exact hashes are recorded in
[evidence](evidence/panel-large-offline-checkpoint.json). Synchronous MAC clocks
and cached compiled dependencies limit this test to functional diagnosis.

Source inspection shows whole-packet round-robin arbitration with2KiB ingress
buffers. A1514-byte committed frame leaves roughly534bytes of headroom. Waiting
for two other complete frames costs at least758cycles at W4, or380at W8,
before pipeline/CDC overhead. This is a scheduling-headroom hypothesis, not a
measured overflow cause or proof that widening alone fixes hardware losses.

### Large-frame reproduction result and width candidate

W4/P3/128-frame run FAIL: `Input buffer overflow` at543676ns, followed by
scoreboard byte/sequence mismatch at562452ns. Thus the synchronized MAC-level
model reproduces ingress loss without host sockets. The first mismatch after
overflow does not by itself prove unrelated byte corruption. Raw failure is
retained in `evidence/panel-large-w4-128.log`. W8 comparison remains RUNNING;
no W8 functional or hardware PASS is claimed.

Panel generator supports explicit `--switch-width 8` or16; default4 remains
byte-identical to the existing generated panel3-switch-v3 RTL. Width validation
and all three elaborations PASS. Separate W8 frozen-source synthesis is running
under `evidence/panel3-switch-v3-w8`; original hardware image and result folders
are untouched. Before any candidate load: finish functional simulation, measured
resource checks, routing, timing and CDC review. No hardware access in this step.

### Offline panel report admission gate

`scripts/qualify_panel_candidate.py DIRECTORY` verifies frozen source hashes,
requires all measured routing reports, checks resource budgets, performs exact
CDC endpoint review, checks physical timing/Gray bounds and rejects blocking DRC.
It emits `offline_qualification.json`; product acceptance always remains false.
Replay of retained V3 reports PASS in a temporary directory, without changing
historical evidence. Missing-report, negative-setup and corrupted-source-hash
controls rejected as expected. Candidate W8 currently PENDING_REPORTS; its Dell
job waits for the common build lease, and large-frame simulation is still running.
Local manifest metadata now explicitly states one disabled CPU port and KD02
UART; frozen source hashes unchanged, submitted remote manifest unchanged.

### W8 large-frame first stage

At2254013ns the synchronized3-port W8 test passed128frames per port,
1514bytes plusFCS,12-byteIFG,with byte/count checks. All3steady EOF spans
147648cycles match the target147648cycles. Congestion intentionally produces
output-overflow warnings; recovery/whole-test completion is still pending.
This is partial simulation evidence, not full suite or hardware PASS.

### Width8 reset replica review — 2026-10-21

Routed checkpoint inspection identified22FDRE reset_request registers with
identical INIT1,sys_clk,D,constantCE1/R0. Exact input signatures and route
checkpoint/report hashes bind the replication proof. The CDC endpoint review
normalizes only these proven replicas onto the existing target allowlist;
17CDC-11 paths plus one tool-recognized CDC-9 target cover the expected18.
Raw findings and timing constraints remain unchanged. Offline report gates PASS.
Changed-replica-data negative control rejected; original V3 report replay PASS.
The first audit command failed only at multi-object report_property after TSV
capture; corrected bounded per-cell inspection completed successfully.

Large-frame W8 congestion stage PASS at2981205ns:2of40frames delivered under
intentional output stall, overflow count exactly38; no inference of lossless
oversubscription. Final recovery burst still RUNNING. Bitstream packaging was
submitted offline after report admission; no hardware programming is admitted
until the remaining simulation completes positively. Retained board image unchanged.

### Width8 bitstream packaging and minimum-frame regression

Dell bitgen completed, finalDRC0errors, downloaded bitstream SHA256
`d1ac47f37aeeb5d0a9a13fe405d88535409713620329068d6cf415000d8a6d20`.
Bitstream/finalDRC/log hashes verified against the remote copies. Packaged only,
NOT_LOADED; hardware admission still waits for positive simulation completion.

Separate P3/W8 regression with128minimum-size frames per port,12-byteIFG,
congestion/counter/recovery stages is RUNNING. New `--minimum` generator flag
preserves default large-fixture bytes exactly. GHDL analysis metadata matches
current source SHA1 for all327RTL/SatCat5 files inspected; this is source/cache
consistency evidence, not a clean rebuild or an independent executable-link audit.
No hardware leases or board accesses in this step.

### Batched receiver physical comparison — 2026-10-21

All3leases protected finite cycle tests on unchanged retained W4/V3. Remote
GCC build/self-test PASS; received source hash matches repository C source.
10kframes/10kpps per stream PASS without socket or new FPGA errors.
100kframes/80kpps1514B per stream FAIL: FPGA overflows892/1194/464;
receiver socket drops3910/4771/4244. All missing test sequences exactly equal
corresponding FPGA overflow plus socket drops; packet accounting includes4foreign
background packets. No duplicated/reordered/malformed/wrong-source sequences or
new PHY/CRC/final-revert events. Host socket drops total12925 versus157250 in
previous single-packet receiver run,91.8% reduction; still not lossless. Two-run
comparison, not an isolated repeated benchmark. No FPGA load/reset/NIC tuning.
Own pktgen unloaded,3carrierUP/flags0x1003,allleases/SSHreleased. Source,binary,
raw snapshots and results in [evidence](evidence/pktgen-batched-cycle-summary.json).

## Width8 complete simulation and physical load — 2026-10-21

Both P3/W8/128-frame regressions completed PASS: large-frame at4716133ns,
minimum-frame at288405ns, including congestion counter checking and recovery.
After all offline gates, same3leases covered USB1-1 identity, hash-checked SRAM
load (OpenOCD0,ID13636093), fresh KD02capture,24byte-exact frame cases PASS,
10kframes/10kpps per stream PASS, then100kframes/80kpps per stream FAIL.
NoFlash/OTP/Si/Booster/management or NIC tuning writes.

| Receiver | FPGA overflow | Host socket drops | Missing |
|---|---:|---:|---:|
| enp21s0 |1|0|1|
| enp23s0 |0|0|0|
| enp25s0 |0|2458|2458|

All three missing-sequence equations hold exactly. No CRC/PHY/final-revert,
duplicate/reorder/malformed/wrong-source events. FPGA overflows reduced from
2550 in previous W4/batched-host run to1, but zero-loss acceptance is NOT_MET.
Cause/location within the burst of this remaining event is unmeasured; no
startup explanation or buffering fix is assumed. Host receive loss remains
independent. Own pktgen unloaded, all3carrierUP/flags1003; leases/SSH released.
Retained image is now W8 SHA256
`d1ac47f37aeeb5d0a9a13fe405d88535409713620329068d6cf415000d8a6d20`.
[Current result](evidence/panel-w8-hardware-summary.json). Next offline work:
inspect remaining ingress headroom and optimize host receive path before a
separately justified high-rate run. No full11port/CPU/SoC acceptance claim.

## Optional memory-mapped host receiver — 2026-10-21

Candidate `--rx-ring` mode uses Linux TPACKET_V2 PACKET_RX_RING,16MiB per
socket,8192slots of2048bytes. It polls only when the current slot is kernel-owned;
acquire/release ownership and bounds checks precede a bounded payload copy.
Tuple/sourceMAC/sequence/header checks and kernel socket-drop rejection remain.
Default recvmmsg32 mode retained. Setup failure rejects the run without fallback.

GCC warnings-as-errors, AddressSanitizer/UBSan and synthetic full/partial batch,
ring ownership, malformed offset/length and truncation controls PASS. Live ring
performance NOT_RUN; tests do not substitute for kernel/NIC measurement.
Implementation based on [Linux kernel documentation](https://docs.kernel.org/networking/packet_mmap.html).
No hardware access or gateware changes in this step. Next bounded experiment:
low-rate admission followed by original80kpps cycle, same W8image and all3leases,
recording FPGA and socket losses separately.

## PACKET_MMAP physical results — 2026-10-21

Same retained W8image; all3leases cover receiver installation/self-test and
finite traffic. No FPGA reload/reset, NIC tuning, management or persistent
changes. Both long-frame10kpps and80kpps cycles PASS. At80kpps, all300000
1514-byte frames delivered exactly once/in order with source/header checks,
zero socket drops, exactly100000checkedEOF per FPGA ingress and all4error
counters zero. Receive interval estimates approximately984Mb/s wire per port;
not hardware timestamping or a long-duration proof. The earlier W8run's one
FIFO overflow remains a retained unexplained FAIL, not erased by this PASS.

Minimum60-byte frames at10kpps PASS. Requesting1488095pps per stream did NOT
produce line rate: pktgen actually reported331033/193460/330998pps. First trial
FAIL with49391/49129missing frames on two destinations, none on the third,
zero socket drops and zero FPGA ingress error/overflow. I210 cumulative counters
matched losses; a separately instrumented repeat established exact deltas:

| Receiver | Missing sequences | I210 rx_missed_errors delta | Socket drops |
|---|---:|---:|---:|
| enp21s0 |0|0|0|
| enp23s0 |49375|49375|0|
| enp25s0 |49324|49324|0|

All FPGA ingress checkedEOF100000/errorcounters0 in the repeat. This isolates
observed missing frames to host NIC receive overruns under this fixture load;
it does not establish minimum-frame switching at1Gb/s. Next: inspect dedicated
NIC IRQ/NAPI scheduling and pktgen CPU assignment, record baseline, then bounded
reversible host tuning with restoration. No FPGA buffer increase justified solely
by these I210 losses. Own pktgen unloaded, all3carrierUP/flags1003; leases/SSH
released. [Structured evidence](evidence/panel-ring-hardware-summary.json).

## EKF topology and RX-depth trial — 2026-10-21

Read-only inventory under3leases: i3-7102E2physical cores/4logicalCPUs,
pktgen defaultCPU0/1/2; some active I210RXqueue IRQs compete on theseCPUs.
All3NIC RXrings256descriptors, supported maximum4096. IRQ contention is a
hypothesis; no affinity changes made. Snapshot preserves full queue/IRQ data.

Bounded single-variable RX256→4096 trial restored256in finally on all3NICs,
with successful readback. Traffic NOT_RUN: configuration briefly dropped all
PCSlinks and strict pretraffic window rejected mask0. This is admission failure,
not measured loss with4096rings. After restoration fresh3-packet masks7/7/7,
allcarrierUP/flags1003,pktgenabsent; leases/SSHreleased. W8SRAM unchanged.
New passive `wait_panel_ready.py` waits at most4fresh3-second windows, each
capture bounded10s, and never resets/reconfigures hardware. Real restored
window accepted; transient/missing/stale/error/link/gap controls rejected offline.
Next trial must pass fresh readiness before starting the existing strict test.
[Evidence](evidence/ekf-rx-tuning-summary.json).

## Settled RX4096 experiment — 2026-10-21

Under all3leases, RX256→4096 on dedicated I210s only. Bounded fresh ready
window PASS before starting strict cycle test; after trial finally restored256
on all3NICs with readback and separate positive fresh PCS window. CleanupPASS,
carrierUP/flags1003,ownpktgenabsent,allleasesreleased. NoIRQ/coalescing/FPGA/
Flash/Si/management/Booster changes.

100kminimum frames per stream, requested1488095pps: FAIL. Actual rates remain
in generator reports and structured summary, not replaced by requested rate.
Loss conservation:

| Receiver | Missing | I210 missed delta | Socket drops |
|---|---:|---:|---:|
| enp21s0 |12591|0|12591|
| enp23s0 |45551|45551|0|
| enp25s0 |44737|44737|0|

No new FPGA PHY/CRC/revert/ingress-overflow events. Larger NIC rings alone did
not cure host receive limitations. Next single-variable experiment: separate
pktgen execution from active RX/NAPI CPU allocation, preserving/restoring the
exact affinity baseline. Fullminimum1Gb/s remains NOT_TESTED. No resource
increase in FPGA justified by these host-accounted losses.
[Evidence](evidence/ekf-rx4096-ready-summary.json).

## Explicit pktgen CPU assignment — 2026-10-21

Generator helper accepts one available CPU per source; repeated CPUs place
multiple devices on one owned pktgen thread. Cleanup deduplicates threads.
Default assignment unchanged. Offline default/shared/invalid CPU tests PASS;
real shared-thread cleanup subsequently confirmed owned module unload.

All3leases cover unchangedW8 and finite minimum-frame cycles. SMT siblings
confirmed0/2 and1/3; generator assignments0,2,0 exclude the physical core with
activeRXqueue2IRQs (effective3/1/3), recorded before trial. Receivers remained
scheduler-controlled, and TXcompletionIRQ placement was not changed.
10kpps per stream PASS. Requested1488095pps,100kframes per stream FAIL:
actual260875/277474/260974pps, FPGA exact100000ingress each/errors0.

| Receiver | Missing | NIC missed delta | Socket drops |
|---|---:|---:|---:|
| enp21s0 |42138|42138|0|
| enp23s0 |32630|28095|4535|
| enp25s0 |49391|49391|0|

Every missing frame remains accounted for on host receive. Generator placement
alone does not cure the fixture limitation. NoIRQ/ring/coalescing/FPGA/
Flash/Si/management/Booster changes. Ownpktgen unloaded,all3carrierUP/flags1003,
leases/SSHreleased. Fullminimum1Gb/s still NOT_TESTED. Further repeated trials
need a new measurement or host datapath change; do not count slower offered
traffic as line-rate qualification. [Evidence](evidence/ekf-cpusplit-summary.json).

## Alternative host datapath prerequisites — 2026-10-21

Primary-source review: DPDK25.11 IGB PMD explicitly supports I210;
Linux upstreamv7.0 igb exposes AF_XDP pool setup and advertises XSK zero-copy.
These are compatibility indicators, not actual EKF runtime/performance proof.
Sources: [DPDK IGB](https://doc.dpdk.org/guides-25.11/nics/igb.html),
[Linux igb](https://github.com/torvalds/linux/blob/v7.0/drivers/net/ethernet/intel/igb/igb_main.c),
[AF_XDP API](https://docs.kernel.org/networking/af_xdp.html).

Read-only EKF preflight under3leases confirms kernel7.0.0-38,
CONFIG_XDP_SOCKETS/BPF enabled, igb-bound3NICs and no existing XDP program in
link snapshots. All3NICs share IOMMUgroup21 with additionalenp22s0/enp24s0
and bridges. [VFIO group requirements](https://doc.dpdk.org/guides-25.11/linux_gsg/linux_drivers.html)
make the selected3NIC-only rebind unsuitable without touching additional devices.
No unbinding, module loading, XDP attach, network traffic or driver/config changes.
Leases released. Actual zero-copy bind remains NOT_RUN.

Choose AF_XDP prototype retaining igb. EKF pkg-config cannot locate libxdp,
libbpf or DPDK development packages. Ubuntu noble libxdp1.4.2/libbpf1.3.0
runtime+headers and libelf headers downloaded/extracted into isolated project
sysroot, package hashes recorded; no host/EKF system package installation.
GCC warnings-as-errors link/loader smoke PASS locally without any socket/BPF
operation. Default precompiled XSK BPF objects are present in package sysroot.
This is dependency preparation only; EKF linking and datapath performance remain
unverified. Next bounded receiver must verify actual zero-copy, own/restore its
XDP attachment and leave preexisting programs untouched, with existing3leases.
[Decision](evidence/ekf-fastpath-decision.json),
[dependencies](evidence/af-xdp-dependencies.json).

## Bounded AF_XDP receive probe candidate — 2026-10-21

New `afxdp_rx_probe.c` is an explicit-execute,3-dedicated-NIC-only prototype
with inherited boardlease validation,8MiBUMEM,2048aligned4096-byte chunks,
and1–15s receive window. NativeXDP/zero-copy required; actualXDP_OPTIONS checked,
no copy fallback. A private XSKMAP/program redirects only queues present in its
ownedmap; missing entries fall back to XDP_PASS. libxdp automatic program loading
is inhibited; manual ownership is controlled explicitly.

Preexisting XDP in anymode rejects execution. ProgramID published BEFORE attach;
UPDATE_IF_NOEXIST prevents replacing an existing native program. Normal teardown
requires currentID==ownedID and kernelold_prog_fd comparison, deletes owned socket/
UMEM/map/program descriptors,then requires no XDP attachment. This is count-only
receive/probe, not the existing sequence-qualified load test.

Compilation and ASan/UBSan bounds/chunk/options, duplicateUMEMownership,
recycling and foreign/zero/same detachID controls PASS offline. No BPFload,
socket creation or device access occurred. Setup calls are not yet externally
watchdog-bounded: interruption/KILL/error-injection cleanup wrapper remains
required before physical admission. Actual zero-copy and performance NOT_RUN.
[Candidate](evidence/afxdp-rx-probe-candidate.json).


## AF_XDP watchdog fault controls — 2026-10-21

Ten offline controls PASS (`scripts/test_afxdp_watchdog.py`), including a real
child ignoring SIGTERM and killed after a bounded deadline, interrupted child
termination, foreign replacement retained, malformed/ambiguous ownership rejected,
preexisting XDP rejection and cleanup/inspection failure reporting. The mocked
kernel state is explicitly simulated; no network, BPF or board access occurred.
The C probe with new lease-guarded inspect/owned-cleanup commands compiles with
warnings-as-errors and its ASan/UBSan self-test passes.

`run_afxdp_probe.py` is experimental, not admitted to hardware yet. Remaining
review covers signals outside the child-watch loop, inspection/control timeouts,
and reporting if restoration itself fails. Actual EKF zero-copy bind and
minimum-frame throughput remain NOT_RUN. See
[evidence](evidence/afxdp-watchdog-tests.log) and
[candidate status](evidence/afxdp-rx-probe-candidate.json).


## AF_XDP cancellation and control deadlines — 2026-10-21

Expanded suite: **15 offline tests PASS**, including actual SIGTERM delivered to
this test process while watching a sleeping child. SIGINT/SIGTERM now request
cancellation through child termination, bounded control/cleanup and PCS readiness
reporting; handlers remain installed until evidence is written. Inspect/cleanup
helpers and readiness subprocesses share process-group TERM/KILL deadlines.
An initial query failure rejects launch; a post-child query failure can still
invoke the C helper with the published owned ID (the helper rechecks current ID
and uses atomic old_prog_fd). Unknown final state cannot pass. Failed spawn and
cancel requests have explicit failing outcomes. Lease checks no longer use an
assert that Python optimization could disable.

These tests use simulated attachment state, not a real XDP program. No device
access occurred. Next step is a bounded single-NIC zero-copy capability probe
under all three existing leases, followed by verified empty XDP and fresh PCS
readiness. This does not admit sequence/performance claims. Uninterruptible
kernel calls and SIGKILL of the supervisor remain outside userspace recovery.


## EKF AF_XDP native zero-copy capability — 2026-10-21

**PASS capability only** on I210/igb `enp21s0`, queue2, kernel7.0.0-38-generic.
The 2s probe required XDP_ZEROCOPY and verified XDP_OPTIONS_ZEROCOPY; no copy
fallback. Owned program644 attached and normal teardown removed it. Independent
post-child and post-cleanup queries showed all XDP IDs zero. Before/after RX/TX
rings match. First post-detach PCS window was not ready; second fresh window
passed all3links. Final console checks: all3dedicatedNICs carrier1/flags0x1003,
no pktgen module. All3shared leases held throughout and released after export.
Source/wrapper hashes match local sources. No FPGA programming, traffic generation,
VFIO, IRQ, ring tuning, management NIC or Booster changes.

Received0packets: this proves socket mode and normal teardown only. It does not
prove packet delivery, exceptional kernel cleanup or minimum-frame throughput.
Next is a sequence-qualified AF_XDP receiver with bounded low-rate traffic.
[Raw evidence and summary](evidence/afxdp-probe-hardware-2026-10-21/summary.json).


## AF_XDP sequence receiver candidate — 2026-10-21

Added bounded source-qualified pktgen scorer, read directly from validated UMEM
RX descriptors before recycling. Optional COUNT/SIZE/SOURCE_MAC arguments activate
it; a sequence failure prevents successful probe exit. Limits100000frames,
sizes60/512/1514 and existing15smaximum remain. Scorer tracks unique/missing,
duplicate/reorder/out-of-range, wrong source, foreign tuple and malformed length/
fragmentation. Untagged IPv4/UDP only; foreign/VLAN traffic is counted separately.

ASan/UBSan controls PASS for all3sizes, gaps, duplicates, order/range, bad source,
magic/EtherType, fragment flags, IP/UDP/actual length and every truncated length
0..57; upper sequence100000 checked. Probe warnings-as-errors build and prior
UMEM self-test PASS. No hardware accessed this turn. Earlier zero-copy bind PASS
applies to the previous source revision only; this revision has not received
physical traffic. Lifecycle/orchestrator sequence admission and post-attachment
PCS gating remain before the first low-rate hardware test.
[Candidate](evidence/afxdp-sequence-candidate.json).


## AF_XDP wrapper sequence admission — 2026-10-21

18offline lifecycle/admission controls PASS. Optional --count/--size/--source-mac
are validated together and forwarded to the receiver. Sequence mode requires
exactly one PASS_SEQUENCES record, exact expected/unique count and integer zero
missing/duplicate/reorder/invalid/source/malformed counts. Missing, duplicate or
inconsistent records cannot pass even if the RX mode probe reports success.
Successful status explicitly remains PASS_SEQUENCES_NOT_THROUGHPUT. Existing
ownership, restoration and cancellation gates remain active. Dry-run parsing PASS
without device access. Actual traffic has not run with this revision.

Next prerequisite is generator synchronization after READY_ZERO_COPY and a fresh
PCS-ready window; attaching XDP can renegotiate I210 and the previous hardware
probe demonstrated a transient link window. No automatic generator is introduced
by the current wrapper change.


## AF_XDP post-attach traffic admission — 2026-10-21

22offline controls PASS. Optional --ready-notice requires full sequence settings
and15sreceive window. The watchdog invokes admission once after READY_ZERO_COPY;
a bounded10s fresh single PCS window must pass while the receiver is alive and
not cancelled. Only then is an exclusive new JSON notice created with interface,
queue, expectedcount, size, sourceMAC and monotonic timestamp. Existing notices
reject the invocation; no receiver marker means no admission and cannot pass.
Admission failure terminates the child while preserving owned-program ID for
existing guarded teardown. Readiness callback tests use real offline children;
there is no board/BPF/network access. The callback's PCS helper itself has not
run in this revision on hardware. This change does not launch a generator.

Next is an owned bounded single-stream orchestrator which validates this notice,
limits traffic to its remaining receive window and conserves NIC/FPGA counters.


## AF_XDP traffic deadline admission — 2026-10-22

Receiver now publishes its actual CLOCK_MONOTONIC RX_DEADLINE_NS before READY.
Wrapper requires exactly one deadline for PCS admission and >=4sremaining after
the fresh readiness window. Source revision compiled with GCC warnings-as-errors;
UMEM self-test PASS. Existing22watchdog tests PASS after callback interface update.
New4offline admission groups PASS: exact tuple, stale/future/missing deadlines,
insufficient receive interval, wrong NIC/queue/MAC/count/size and boundedtrial
settings. First trial limits1..1000frames at1000pps. Notices older250ms reject.
No HW access occurred. These are admission helpers, not a complete executor;
bounded generator setup/teardown, receiver supervision and NIC/FPGA conservation
are still required before a physical traffic trial. No new throughput claim.


## Single-stream executor prototype — 2026-10-22

Added run_afxdp_single.py: unique evidence directory, dedicated-pair limits,
root/exactlease guard, receiver supervisor, fresh readiness notice validation,
2s generator deadline, cancellation forwarding, before/after passive FPGA captures
and ethtool RX stats, receiver completion and generator module absence checks.
Interim success explicitly requires NIC review; not hardware admitted yet.
Generator SIGINT/SIGTERM now enters owned cleanup; stop proc write has a3s
subprocess deadline. Existing generator instance remains rejected.

Python compilation, device-free executor dry run, pktgen limit/CPU mapping
controls,22watchdog and4admission groups PASS. No physical access this turn.
Still required: mocked full executor fault scenarios, strict ethtool deltas and
FPGA frame conservation, independent post-failure XDP/PCS restoration checks.
The earlier empty zero-copy bind does not qualify this executor or sequence path.


## Single-stream strict evidence and fault controls — 2026-10-22

Executor now requires unchanged NIC counter schema, essential RX/error counters,
no counter reset and zero deltas for error/drop/missed/fifo/timeout counters.
FPGA telemetry must be valid with advancing generations/no gaps/all3PCSready;
exact3bank schema, no error/drop delta, and sorted checkedEOF deltas[0,0,count].
This conserves the single ingress stream without assuming a cable-to-bank map.
Independent XDP-empty query and fresh PCS check now run in finally, including
failed admission. Unknown restoration cannot pass. Success is PASS_SEQUENCE_TRIAL,
still explicitly finite sequence proof rather than wire-rate qualification.

4offline evidence-check groups PASS. Full executor mocked success and8faults
(NIC loss, FPGA loss, generator timeout, foreign XDP, PCS failure, receiver failure,
stale notice and cancellation) PASS; stale notice never launches generator and
all faults execute independent restoration queries. No hardware accessed.
Next is the first actual1000frame/1000pps single-stream attempt under all3leases;
actual new-source delivery and timing of generator setup remain unmeasured.


## First AF_XDP sequence trial attempt — 2026-10-22

**FAIL admission; traffic NOT_RUN.** All3leases held. enp21s0queue2 again bound
verifiedzero-copy, ownedprogram648. First fresh3sPCSwindow afterattach NOT_READY,
so no readiness notice and generator never launched. Receiver reported0/1000,
normalcleanup removedownXDP. Subsequent restoration readiness passed in second
window; executor independent XDP-empty and freshPCS checks bothPASS. pktgen
absent; RX/TXrings byteidentical before/after; all3NICs carrier1flags0x1003.
Source hashes verified, evidence exported and leases released. NoFPGA/reset/
management/VFIO/IRQ/ringtuning/Boosterchanges. This is neither delivery nor
throughput proof. Preserve this failed attempt rather than treating cleanup as
successful traffic qualification.

Next adjust post-attach gate to permit atmost2freshwindows within its existing
10sdeadline and retain >=4sactualreceivewindow requirement. The readiness check
must still pass; no forced-link or reset bypass is proposed.
[Evidence](evidence/afxdp-single-hardware-2026-10-22/summary.json).


## AF_XDP second-window physical result — 2026-10-22

1000/1000minimumframes enp23→21 atrequested1000pps received in verifiedzero-copy:
no missing/duplicate/reordered/source/header/XSKdrop errors. Gate passed second
freshPCSwindow;23offlinegatecontrols passed beforeattempt. Overall **FAIL**:
FPGA checkedEOF27/24/1025 instead of exactsingle-stream counts, allcause/error/
overflowdeltaszero. Surplus27/24/25frames unexplained. Independentoffline NIC
review additionally found negative queue deltas(tx_queue_2_packets−162,
tx_queue_2_bytes−51733,rx_queue_2_bytes−19488); strict NIC gate therefore also
cannot pass. Error/drop/missedcounterdeltaszero does not excuse queue resets.

Generatorcompleted1000/errors0 andunloadedownmodule. OwnXDP651removed,
independentemptyXDP/freshPCSPASS,ringsunchanged,all3NICscarrier1flags1003.
All3leasesreleased; noFPGA/reset/IRQ/VFIO/management/Boosterchanges. Earlier
firstwindowadmissionFAIL retained. Nextoffline investigate surplusframes and
NICqueueresets acrossattach/detach beforeanynewtraffictrial. Finite lowrate
sequence delivery is established; fulltrial andwire-ratequalification arenot.
[Evidence](evidence/afxdp-single-v2-hardware-2026-10-22/summary.json).


## Offline phase and queue-lifetime audit — 2026-10-22

Reconstruction of retained captures shows checkedEOF **+10/0/0 before generator
admission**, including+8/0/0within the settled post-attach window. Thus not all
surplus frames can be generated test frames. Their sources/EtherTypes remain
unknown; no packet capture exists for these windows. Entire trial remainsFAIL.
The audit is reproducible with scripts/audit_afxdp_capture.py; retained-data
regression control PASS. No hardware access or configuration change occurred.

Upstream Linuxv7.0 igb_xsk pool enable/disable calls a queue-disable path that
zeroes both RX/TX ring statistics. igb_ethtool reads these queue statistics;
igb_main nativeXDP transitions also close/reopen a running interface. This
supports a queue-lifetime explanation for observed negative deltas, **an inference
rather than verification of Ubuntu's exact driver binary**. Source URLs/digests
in [review](evidence/igb-afxdp-stat-lifetime-review.json). Do not exempt decreases
within a stable pool lifetime. Future measurements need NIC/FPGA boundaries after
attachment and before detachment, separate restoration checks, plus classification
of all dedicated-NIC traffic. No arbitrary surplus allowance or priorFAIL rewrite.
[Phase audit](evidence/afxdp-single-v2-hardware-2026-10-22/offline-audit.json).


## Dedicated-NIC passive classifier candidate — 2026-10-22

Added explicit-execute, inherited-lease-only observer for the3dedicatedNICs,
max30s, no promiscuous membership or interface changes. Separately classifies
incoming/outgoing metadata: ARP, IPv6/ICMPv6, IPv4, pktgen tuple, VLAN and other
EtherTypes; bounded4samples/class store MACs/length/time only, no payload.
AF_PACKET cannot prove coverage of XDP-redirected incoming frames; only outgoing
host frames may explain FPGA ingress. Truncation, socket errors/drops, missing
statistics or mismatch of socket packet count versus classified frames reject
coverage. Existing FAIL remains unchanged.

4offline classifier groups and dry-run/compile PASS. No raw socket/device access
this turn. Before hardware: mocked socket cleanup/drop/statistics controls,
integration with stable-pool snapshot boundaries and observer lifetime checks.
[Candidate](evidence/afxdp-background-candidate.json).


## Passive observer lifecycle controls — 2026-10-22

Mocked full observer success plus9fault/cancellation paths PASS: open/bind/read/
statistics/close failure, drops, MSG_TRUNC, unread count mismatch and SIGTERM
cancellation. Every created socket is closed even if another close fails;
cancellation is deferred to cleanup and records FAIL coverage. Signal handlers
restore after evidence write. Existing4classifier groups PASS. These tests mock
all sockets and the boardlease; no hardware/network access occurred.

Next is a bounded passive observer during an empty native-XDP bind/detach on the
previously qualified dedicatedNIC underall3leases, no generator or NIC tuning.
Classify actual outgoing metadata before interpreting unexplained FPGA surplus.
The previous whole-trial FAIL and queue reset evidence remain unchanged.
[Lifecycle controls](evidence/afxdp-background-lifecycle-tests.log).


## Passive XDP lifecycle hardware observation — 2026-10-22

All3leases covered25sobserver andempty2szero-copy bind/detach onenp21s0queue2.
No generator. Observer PASS: packetstatistics exactlymatchclassified13/10/10
frames,zero drops/truncation/errors. Outgoing counts: enp21IPv6ICMPv6=2,
IPv6OTHER=3,IPv4OTHER=4; enp23and25 each1ofthose3classes. FPGAcheckedEOF grew
4/2/3, allcause/error/overflowdeltaszero. Background host traffic is physically
observed without test generation; this does not identify old27/24/25surplus.
Observer25sinterval andFPGA sequentialsnapshotinterval aredifferent, so no
exactconservationclaim or guessedsubtraction is made.

Probeverifiedzero-copy andremovedownXDP;freshPCSreadyPASS, all3carrier1flags1003,
leasesreleased. NoFPGA/reset/NICconfig/management/IRQ/VFIO/Boosterchanges.
Sourcehashesverified. Nextstablepoolmeasurementboundaries mustseparate setup/
teardown andexplicitbackground accounting. EarlieroverallFAIL retained.
[Evidence](evidence/afxdp-background-hardware-2026-10-22/summary.json).


## Stable-pool teardown handshake candidate — 2026-10-22

Optional KASLI_AFXDP_TEARDOWN_FD enables a private inherited read-only pipe
validated before any device access. After receive finishes, RX_FINISHED_ATTACHED
is emitted before XDP/pool teardown; exactly ACK byteA within10s permits normal
completion. BadACK/EOF/error/timeout/cancel fails through existing cleanup.
Without the environment variable the earlier mode-probe behavior remains.
Watchdog now supports a finish callback and explicit inherited pipe descriptors;
callback failure terminates the child and keeps ownership output for cleanup.

ASan/UBSan real-pipe positive/negative/EOF/timeout/cancel bounds PASS; strictGCC
probebuild/UMEMselftestPASS;25watchdog controlsPASS, including realchildACK and
snapshotcallback failure. Existing executor mock controlsPASS. NoHWaccess.
These are protocol primitives only: CLI wiring to actual stable-pool before/after
NIC/FPGA snapshots and observer accounting remains before physical admission.
Existing1000sequencePASS/wholetrialFAIL is unchanged.
[Candidate](evidence/afxdp-stable-boundary-candidate.json).


## Stable snapshot CLI wiring candidate — 2026-10-22

--stable-snapshots requires sequence mode and readiness notice. Before admission,
settled PCS telemetry is retained as initial FPGA evidence and ethtool counters
are read while pool is attached, then actual remaining RXdeadline is rechecked.
Privatepipe is created/passed only to this child; finishcallback takes final FPGA
andNIC snapshots before writingACK. Stable NIC deltas must preserve schema, be
nonnegative and have zero error/drop/missed/fifo/timeout increments; failure
withholdsACK and invokescleanup. Parentpipe ends close in finally; missingfinish/
ACK cannotpass. Sequential FPGA/NIC reads remain non-atomic, explicitly labeled.

Snapshot mocked success/reusedwindow and6faultsPASS; CLI dryrun/compilePASS.
Prior25watchdog andexecutor mockcontrolsPASS. NoHWaccess. FullCLI mockedpipe/
signal/failure integration plusexecutor/backgroundconservation wiring remain
beforehardware admission. Stable snapshots alone do not remove earlierFAIL or
prove exactframeaccounting; captured data explicitly carries no conservation
signoff label. [Candidate](evidence/afxdp-stable-boundary-candidate.json).


## Full stable wrapper and executor controls — 2026-10-22

Actual private pipe plus real wrapper callbacks tested with mockedtools: success
and8failures(notready,beforeNIC,afterFPGA,NICreset,missingfinish,cancel,ACKwrite,
receivergone)PASS. Eachparentpipe readFD is verifiedclosed aftercompletion;
faultswithholdACK andstillperformownedcleanup/restorationchecks.25watchdog
controls alsoPASS. No device/BPF/network access occurred.

Executor --stable-snapshots forwards the explicitflag, requires finish+ACK and
uses recordedattached-pool FPGA/NIC before/after values for strictadmission;
setup/teardown captures remainseparate. Existingexactframeconservation isnot
relaxed. Mockedstable success andmissingstableevidencerejectionPASS, existing
wholelifecycle faultcontrolsPASS. First physicalstablecapture remainsNOT_RUN.
A boundeddiagnostic attempt maystillFAILfrombackgroundframes; retainthatresult
ratherthaninferfullqualification. Backgroundaccounting/isolation remainsrequired
beforecompleteconservationclaim. [Controls](evidence/afxdp-stable-cli-tests.log).


## Attached-pool physical diagnostic — 2026-10-22

**1000/1000sequencePASS, stableNICcapturePASS; overallFAILconservation.**
All3leases held; enp23→21,60bytes,requested1000pps. Actual RX nativezero-copy
1000unique/60000bytes, zero sequence/source/header/XSKerrors. Private finish
handshake worked: final3sFPGA+NICsnapshot completed beforeACK anddetach. Independent
stableNIC review confirms unchangedschema, no negative deltas andzeroerror/drop
increments. Thus queue-reset artifact is absent inside this pool lifetime.

StableFPGAcheckedEOF deltas11/0/1000, allcause/error/overflow deltaszero.
11additionalframes onbank0remain unaccounted, so strictwholetrialFAIL retained.
No subtraction based on earlierbackgroundexperiment. OwnXDP658removed; independent
emptyXDP/freshPCSPASS,pktgenabsent,ringsunchanged,all3NICscarrier1flags1003.
Sourceshashverified,leasesreleased; noFPGA/reset/IRQ/VFIO/management/Boosterchanges.
Nextoffline design exactbackgroundaccounting or reversible dedicatedNIC isolation
beforeanothertrial; identicalrerun cannot resolve thismeasurementgap.
[Evidence](evidence/afxdp-stable-hardware-2026-10-22/summary.json).


## Dedicated NIC isolation planning — 2026-10-22

Design plus explicit-execute read-only preflight collector added. Offline tests
PASS that only3dedicatedNICs are admitted and generated commands contain no
network mutations; management/otherNICs rejected. Dry-runPASS, noHWaccess.
Actual inventory and mutation/rollback implementation NOT_RUN. Review actual
addresses/routes/qdisc/filters/NetworkManager identities before deciding an
exactrestore transaction. No global networking shutdown or persistent profile
changes proposed. PrioroverallFAIL remains.
[Design](DEDICATED_NIC_ISOLATION.md),
[candidate](evidence/ekf-isolation-candidate.json).


## Isolation read-only hardware preflight — 2026-10-22

All3leases, no mutation. All3NICs NMmanaged/autoconnectyes; enp21activeautomatic
IPv4/IPv6profile currentlygettingIPconfiguration andIPv6linklocal, othersno
addresses. NoIPv4routes/master/TCfilters; mq+4fq_codel qdiscs. Toolsavailable,
noexistingnamednetns. Collectorhashverified,evidenceexported,leasesreleased.
This explains a plausiblebackgroundsource, not exactpreviousframeattribution.
Nextoffline reviewper-device runtimequiesce/restore as smalleralternative to
namespace movement; persistentprofiles/globalnetworkservices stayuntouched.
[Inventory](evidence/ekf-isolation-preflight-2026-10-22/summary.json).


## Runtime quiesce offline plan — 2026-10-22

Pureplanner generated12device-scopedoperations withundo fromretainedinventory;
no shellcommands executed. Recordedbaselineplan and10bad-inventory controlsPASS
(managementNIC,wrongidentity/master/address/route/filter/IPv6/queue/manager/profile).
No persistent/globalNM operations planned. Namespace movement notselectedforfirst
candidate. NoHWaccess. Mutationrunner/journal/rollbackverification stillrequired;
oldoverallFAIL remains. [Controls](evidence/ekf-quiesce-plan-tests.log).


## Quiesce journal/rollback engine — 2026-10-22

10offline modeltestsPASS: every12action boundary before/aftereffect(24cases),
reverseattemptedundoincludingambiguousfailedaction,undoerrorcontinuesothers,
SIGINT-styleexception/cancel,quiet/testrejection,existingjournal andjournalerrors
before/aftermutation. Actualtemporaryjournalfile/directoryfsync used. NoHWaccess.
Enginecontainsno commandexecutor. Stable identity/readback/signalboundedhardware
callbacks andfreshinventoryadmission remainbeforefirstdeviceconfigurationchange.
[Candidate](evidence/ekf-quiesce-transaction-candidate.json).


## Quiesce I/O allowlist and readback controls — 2026-10-22

9offlinecontrolsPASS. Backend reconstructs only fixednmcli runtimeproperties,
dedicateddisable_ipv6 sysctl andlinkup operations; rejectsmodifiedcommands,
managementNIC/globalIPv6 paths before any backendcall. Eachlivecommand has6s
subprocesstimeout, no shell; explicitlive/root/exactboardlease required. Before
mutationandreadback, verify name/MAC/PCI/ether/master/XDP. Ambiguouscommandfailure
stillrethrowsafterreadbackevenifdesiredstateobserved, forcingattemptedrollback.

Tests injectfakecommands, includingtimeoutaftereffect,identity/readback mismatch,
wronglease andsubprocesstimeout argument; noactualcommands/HW. Backendexistsas
module, not a standalonequiesceCLI. Fulljournal/backendfaultintegration and
independentrestorepolicychecks remainbeforephysicaladmission.
[Candidate](evidence/ekf-quiesce-io-candidate.json).


## Independent restore and full model integration — 2026-10-22

Pureverifier compares freshobservedPCI/MAC/name/master/XDP, linkflags/MTU/carrier,
IPv6settings, addresses/routes, qdisc/filters andNMmanaged/autoconnect/UUID/profile
policy. Identicalstate+11mismatchcontrolsPASS; addresslifetimes alone excluded as
naturallyvarying. No NM internalstate or completepersistentprofilebyteproof.

Journal+allowlistedIO+independentverifier integratedmodel success and12ambiguous
post-effecttimeoutcasesPASS. Realtemporaryfsyncjournals used, allcommandsmocked.
A test-model sysctlkey-parsing bug was corrected before finalpassing run; no
productiondevicecommand was involved. Modeldoesnotprove actualNM/DHCP/address
regeneration. NoHWaccess. Nextfreshpreflight/cancel/quiet/finalrestoreCLI plus
quiesce-only physical lifecycle must precede newtrafficqualification.
[Evidence](evidence/ekf-restore-integration-candidate.json).


## Quiesce-only controller offline — 2026-10-22

Added explicitroot/lease guardedCLI, freshinventory+NMpolicy admission, exclusive
journal and relatedprofile SHA256 snapshots (neverprofilecontents/secrets).
Quietgate requires noIPaddresses, fresh3PCSready andnoFPGAcountmovement in3s.
No packetgenerator/testtraffic in thiscontroller. Restoration independently
collects PCS,fullobservedinventory andprofilehashes evenifanothercheckfails.
Cancellationrequests deferredthroughrollback; oldprofiles/globalNMuntouched.

3profilehashcontrolsPASS (relatedselection/change,missingrequired,symlink).
Fullcontroller realtempjournal/profilehashes withmockedtools success+5faultsPASS:
remainingaddress,unexpectedframe,profilechange,restorationPCSfailure,SIGTERM.
All12undos verifiedinvoked. Dryrun/compilePASS. NoHWaccessthisturn. ActualNM
policy/addressregeneration remainsNOT_RUN; firstphysicalwindowmustbequiesce-only
underall3leases andprove restoration beforetraffic. Unsupportedprofile/preflight
state rejectsoperation; no guaranteedSIGKILL/powerlossrecoveryclaim.
[Candidate](evidence/ekf-quiesce-only-candidate.json).


## Physical quiesce-only lifecycle — 2026-10-22

**PASS physicalquiesce+restoration, no traffic.** All3leases held. Freshinventory/
profileadmissionPASS;12journaledoperations applied/independentlyreadbackverified,
then12undosinreverseorder. Quiescedports hadnoIPaddresses; freshPCS7/7/7 and
3svalidtelemetry checkedEOF/cause/error/overflow deltasallzero. No generator,
XDPattach orFPGAprogramming inthiswindow.

IndependentrestorationcomparisonPASS, norestorationerrors, relatedprofilefile
sets/SHA256unchanged. Sysctl/runtimeNM/link/address/route/qdisc/filter/identity
checksrestored. Consoleconfirmedall3carrier1flags1003,management192.168.2.12UP;
pktgenabsent. Sourcehashesverified, evidenceexported andleasesreleased.
EarliertrafficconservationFAILsremain; quietlifecyclePASSisnottrafficproof.
Nextoffline composefixed1000frame1000pps stableAFXDPtrialinsideproventransaction,
thenfault-testtrafficfailure/restorationbeforephysicaltrafficretry.
[Evidence](evidence/ekf-quiesce-only-hardware-2026-10-22/summary.json).


## Quiesced AF_XDP traffic composition offline — 2026-10-22

Quiescecontroller now has explicit --traffic-probe opt-in; defaultstillquiesce-only.
Fixedenp23→21,1000frames,60bytes,1000pps stableAFXDPtrial runsinsidejournaled
transaction afterquietadmission. Callbackrequires strictinnersequence/FPGA/NIC
result plusindependentXDPempty/PCSready/pktgenabsent/stableACKevidence. No prior
failureisconvertedtoPASSmerelybecauseconfigurationrestored. Trafficwatch bounds
execution90s andallows60sownedcleanupafterTERM beforeKILL; uninterruptiblekernel
calls/supervisorKILLstillrequirejournal-baseddiagnosis,notautomaticguarantees.

Offlinehelper success+11rejectionpathsPASS. Fullcontroller trafficpass/fail/
timeout/cancel all12undos andindependentrestorePASS underfakebackend; existing
quiesce-onlyfaultsretainedPASS. NoHWaccess. Provenphysicalquiesce-only result
appliestopreviousdefaultmode; composedtrafficrevisionphysicalNOT_RUN. Next
singlebounded1000frameattempt underall3leases, no rateincrease.
[Candidate](evidence/ekf-quiesced-traffic-candidate.json).


## First quiesced traffic attempt — 2026-10-22

**FAILPCS admission; generator NOT_RUN; restorationPASS.** All3leases held;
quietquiescegatepassed. NativeXDP/zerocopybind onenp21queue2succeeded(own661), but
postattachfreshwindows linkmasks[7,6,6] then[6,7,7] didnotmeetallpacketsready.
No readinessnotice or generatorfile,0received, no loss/performanceclaim.
ReceiverfinalstatsnotvalidbecauseadmissioncancelledbeforestablefinishACK; not
interpretedas a NICpacketerror. OwnXDPremoved; innerindependentXDPempty/PCSPASS.

All12runtimechangesundone; outerindependentrestorecomparison/profilehashesPASS,
ringsunchanged,all3carrier1flags1003,management192.168.2.12UP. Evidenceexported,
sourcehashverified,leasesreleased. NoFPGAprogramming/management/globalNM/profile/
Boosterchanges. Nextoffline inspectboundedreadytiming: potentially3freshwindows
withinexisting10sgate andactual4sRXremaining; neverforce readiness orresetbypass.
Earlierfailuresretainindependentrecords.
[Evidence](evidence/ekf-quiesced-traffic-hardware-2026-10-22/summary.json).


## Quiesced AF_XDP low-rate conservation PASS — 2026-10-22

**PASS: 1000/1000 minimum frames, exact FPGA conservation, full restoration.**
All three leases held; enp23s0→enp21s0, 60 bytes without FCS, requested 1000pps.
Verified native zero-copy:1000unique/60000bytes, no missing/duplicate/reordered/
source/header/XSKerrors. Stable FPGA checkedEOF deltas0/0/1000, all cause/error/
overflow deltaszero; strict independent NIC delta review passes (no reset/errors).
Final attached-pool snapshot/ACK completed before teardown. Independent XDP-empty,
PCS-ready and pktgen-unloaded checks PASS. All12quiescechanges undone; independent
configuration comparison and relatedprofilehashes PASS, rings unchanged. All3NICs
carrier1flags1003, management192.168.2.12UP; sourcehashesverified, leasesreleased.
NoFPGA/programming/globalNM/persistentprofile/management/Boosterchanges.

Gate now permits atmost3freshwindows inside the same10s deadline, retaining4s
actual RX margin after baseline reads. Offline3readiness controls/stable-wrapper
fault tests PASS before hardware. This run settled in window2, so the added third
window is not demonstrated as the cause of this success. No forced readiness or
counter allowance. Earlier admission/conservation FAILs stay unchanged.

Scope: finite, one-direction, low-rate sequence/header test. No high-rate,
byte-exact payload, concurrent3stream orfull11port signoff. Next definebounded
size/rate profiles offline and stage load increases with the same guards.
[Evidence](evidence/ekf-quiesced-traffic-v2-hardware-2026-10-22/summary.json).


## Bounded10k profiles and preflight rejection — 2026-10-22

Explicit profiles added: sanity1000frames/1000pps/60bytes; min/mid/max10k each
10000frames/10000pps with60/512/1514bytes. Legacy unprofiled path remains capped
at1000pps. Exact profile tuple required; returned inner configuration must match.
Profile/mismatch controls, all4forwarding cases,12trafficrejections, existing
single/controller regressions PASS before first physical10kattempt.

Underall3leases, min-10k rejected at fresh preflight: multiple active NMprofiles,
while currentplanner supports one. No mutation, journal, XDP or generator started.
Retainedinventory: enp21disconnected, enp23Wiredconnection5/UUID2a84db54..., enp25
Wiredconnection7/UUID91a63814..., bothconnecting. Additionalsettingssupplement
couldnotbesavedinroot-ownedtrialdirectory; itisnotpresentedasevidence. Source
hashesverified, all3carrier1flags1003,leasesreleased. No10kqualification ortraffic
lossclaim. Nextfreshrootprofilecollection andper-interfaceprofilemaps withstrict
restorecontrols before retry. Existing1000ppsPASSunchanged.
[Evidence](evidence/ekf-quiesced-min10k-v1-hardware-2026-10-22/summary.json).


## Three-size quiesced AF_XDP hardware PASS — 2026-10-22

Three sequential enp23s0→enp21s0 trials each delivered 10,000/10,000 frames
at requested 10,000pps: 60, 512 and 1514 bytes without FCS. Native zero-copy,
sequence/header validation, attached-pool final snapshot/ACK and cleanup pass.
Independent replay of raw telemetry confirms checkedEOF deltas 0/0/10000 per
trial, zero FPGA cause/error/overflow deltas and no NIC counter reset or new
error/drop. Missing, duplicate and reordered sequences are zero.

The collector now records all active per-device NM profiles before validation;
planner and restoration checks reject missing, extra, changed, misbound or
unsupported profiles. Offline one/two/three-profile cases, rejection controls,
partial-collection retention and transaction timeout regressions pass. Physical
runs restored both original active profiles; related profile file hashes and
ring settings match before/after. All twelve temporary actions were undone in
each run, independent restoration passes, and all three shared leases are released.
No FPGA image, persistent profile, management or Booster changes were made.
Deployed script hashes match the local sources. Earlier failures remain retained.

Scope: 30,000 total finite, sequential, one-way frames. Requested pacing is not
calibrated wire-rate measurement. Sustained, simultaneous AF_XDP streams,
full eleven-port and SoC coexistence qualification remain pending. Next prepare
bounded higher-rate profiles and rejection controls before staged hardware tests.
[Raw evidence and independently checked summary](evidence/ekf-quiesced-10k-matrix-hardware-2026-10-22/summary.json).


## Next bounded 50k load profiles — offline only

Added min/mid/max-50k: each 50,000 frames at requested 50,000pps, sizes
60/512/1514 bytes without FCS. Nominal wire occupancy including FCS, preamble
and IFG is 33.6/214.4/615.2 Mb/s. These are planned loads, not measurements.
Profile definitions now enforce the 100,000-sequence cap, nominal duration
at most one second and occupancy no greater than 1Gb/s. Seven unsafe definition
cases reject; all seven current profile forwarding cases, twelve traffic
failure controls and readiness admission regressions pass. Hardware NOT_RUN
for these new profiles. Next stage them in order under all three leases,
stopping on failure with independent configuration/profile/counter checks.
[Candidate](evidence/afxdp-50k-profile-candidate.json).


## 50kpps physical matrix — traffic PASS, restoration FAIL

All three sequential enp23s0→enp21s0 trials delivered 50,000/50,000 unique
frames at requested 50,000pps, sizes 60/512/1514 bytes without FCS. Independent
raw replay verifies FPGA checkedEOF deltas0/0/50000 per trial, no cause/error/
overflow deltas, clean attached-pool NIC deltas, native zero-copy and final
snapshot ACK. All150000 sequences pass, without missing/duplicate/reordering.

The complete matrix is **FAIL**: min/mid restore PASS, max restore FAIL.
Before max-50k, enp23/enp25 were disconnected without active UUID/address.
After managed/autoconnect policy restoration, NM activated existing Wired5/7
profiles and IPv6 link-local addresses/routes appeared. Exact observed-state
comparison correctly rejects these differences. Twelve rollback actions were
recorded each time; related profile file hashes and ring settings are unchanged.
Management192.168.2.12 remains UP. XDP removal, pktgen removal and PCS checks pass.
No FPGA/persistent-profile/management/Booster changes or manual address repair.
All leases released. Full observed runtime restoration is NOT claimed.

Series stopped after this failure. Before increasing load, analyze dynamic NM
baseline admission/restoration offline and test the disconnected→activating case.
Finite one-way traffic only; no sustained/wire-rate/full11/SoC qualification.
[Evidence](evidence/ekf-quiesced-50k-matrix-hardware-2026-10-22/summary.json).


## Baseline admission candidate — offline

New pure admission candidate rejects the retained max-50k baseline before any
mutation: two ports have no active profile. Requires all three existing bound
profiles, one established IPv6 link-local per interface, and two observed
baselines passing the unchanged exact comparator. Tests cover historical
rejection, matching synthetic snapshots, changed address, absent address,
tentative/DAD-failed/deprecated/flagged and non-link-local addresses: PASS.
This conservative candidate can reject earlier one/two-profile passing cases.
It does not guarantee future NM stability and does not waive final restoration.
Not yet connected to the live controller; hardware NOT_RUN. Next integrate
before mutations and test rejection/order/rollback with the full controller.
[Candidate](evidence/ekf-baseline-admission-candidate.json).


## Two-baseline admission connected — offline PASS

The live controller now collects initial inventory/NM profiles, validates all
three established baselines, then independently collects the canonical before
snapshot. Both must match before profile hashing, intent journal or mutation.
Writes baseline-admission.json on success; retained snapshots remain on rejection.
No automatic activation, address injection or relaxed restoration comparison.
Controller controls reject disconnected, changed, failed-query and cancelled
baselines without apply/undo/traffic events or a journal. Replay of actual
max-50k pretrial data also rejects without mutation. Success, traffic failure/
timeout/cancel and restoration-failure wiring still pass. Independent transaction
suite passes success and all twelve ambiguous applied-then-timeout cases.
New controller hardware NOT_RUN. Next bounded hardware sanity attempt under
all three leases, only upon current admission; no increased load.
[Controls](evidence/ekf-two-baseline-controller-tests.log).


## Two-baseline physical admission rejection — 2026-10-22

All three leases held; pinned b04509b controller deployed. Sanity attempt rejected
at initial baseline: enp21 disconnected. Read-only device status shows all three
test NICs disconnected. No journal or generator, no quiesce/NIC/FPGA changes.
Management192.168.2.12 UP; source manifest verified and leases released. This
qualifies rejection only, not dataplane or restored runtime. Do not retry the
same admission indefinitely or weaken the final comparator.
[Evidence](evidence/ekf-two-baseline-hardware-2026-10-22/summary.json).

Next offline avenue: audit NM checkpoint implementation/version and bounded
rollback for originally disconnected ports. The official D-Bus API supports
per-device checkpoints and timed rollback with per-device results; an empty
device list includes every device, so it must never be used on this shared host.
Documentation alone does not prove exact runtime restoration of autoconnect state.
No checkpoint was created during this attempt.
[Official API](https://networkmanager.dev/docs/api/latest/gdbus-org.freedesktop.NetworkManager.html#org.freedesktop.NetworkManager.CheckpointCreate).


## Checkpoint alternative reviewed offline

Pinned upstream checkpoint source reviewed; installed EKF version not matched.
Initially disconnected rollback path requests deactivation, but checkpoint record
has no device autoconnect field. Exact asynchronous runtime restoration remains
unproven. Existing admission and final comparator unchanged; no checkpoint calls
added. Next read-only package/version/API/device identity inventory under all
three leases before matching-source audit. [Review](NM_CHECKPOINT_REVIEW.md).


## Installed NM/source identity audit

Read-only all-three-lease inventory confirms1.54.3-2ubuntu3.1, checkpoint API
available and no existing checkpoints. Source archives match DSC hashes/sizes;
checkpoint/device files not targeted by distro patches. Matching code shows
Autoconnect=true clears all block flags, while checkpoint stores no such field.
Thus public boolean restoration is not hidden-state restoration; checkpoint
alone is not admitted as a fix. No hardware configuration changes, leases released.
Next offline define a separate non-quiescing tagged-traffic scope with explicit
background accounting, no exact total-ingress claim, preserving strict tests and
historical FAILs. [Source and inventory review](NM_CHECKPOINT_REVIEW.md).


## Non-quiescing RX evidence scope — offline

Separate pure review implemented. Exact test-sequence/native-zero-copy/ACK proof,
RX/FPGA/NIC error rejection and explicit receiver foreign accounting remain
required. FPGA excess counts are unattributed, not exact conservation. Eight
failure variants reject; three new review and four legacy strict-check groups
PASS. Modeled changes to retained RX data are synthetic, not new HW results.
Not live-integrated; no hardware access. [Design](BACKGROUND_TRAFFIC_TEST.md).


## Background scope connected, classifier controls PASS (offline)

Explicit background executor option requires stable snapshots and source bank,
verifies generator count/size/tuple/errors, and emits a distinct result scope.
Five executor groups (including nine background faults) and three review groups
PASS; cleanup checks retained. C short ARP/IPv6/TCP foreign classification and
all truncated matching-prefix controls PASS under ASan/UBSan with original
sequence cases. No NM calls added. Native probe rebuild/deployment and independent
source-bank/static-policy admission remain before hardware. No HW access.
[Design](BACKGROUND_TRAFFIC_TEST.md).


## Background probe build and static-policy wiring — offline

Native binary build/Werror and device-free self-test PASS, not deployed. Source
bank2 mapping tied to three prior exact enp23→21 trials, not prospective counts.
Background executor now retains read-only policy/inventory/profile hashes around
traffic and independently compares static state; dynamic differences remain visible.
Five executor and two static groups PASS, including ten background fault cases and
seven static mutations. Strict legacy verdict for max50k remains FAIL. Acquisition
callback failure controls and fresh cable/identity confirmation precede HW trial.
[Build manifest](evidence/afxdp-background-probe-build.json).


## Non-quiescing AF_XDP sanity hardware PASS — 2026-10-22

All three leases covered pinned probe deployment/read-only identity checks and
1000 frames of60bytes at requested1000pps, enp23→21, fixed mapped sourcebank2.
Native zero-copy delivered1000/1000 unique test sequences, no missing/duplicates/
reordering/source/malformed errors. Four foreign RX frames separately recorded.
Attached-pool FPGA checkedEOF deltas15/7/1007, all cause/error/overflow deltaszero;
strict NIC error/reset checks PASS. Excess counts remain unattributed, not claimed
as exact total-ingress conservation or equated to receiver foreign count.
Generator count/size/tuple/errors independently checked; snapshot/ACK completed.

Read-only before/after static policy and related profile file hashes PASS. NM
independently moved enp21 from disconnected to activating and added IPv6 link-local
address/routes; these are explicitly reported, not exact runtime restoration.
No NM policy/profile writes, FPGA programming or management/Booster changes.
Independent XDP-empty, PCS-ready and pktgen-absent checks PASS; management.12UP,
leasesreleased. Local replay verified raw RX/generator/counters/static comparison
and every deployed source/binary hash. Acquisition success and four fault cases
were tested offline before the attempt. Native build self-test also passed on EKF.

Finite one-way low-rate RX scope only, no wire-rate/concurrent/full11/SoC signoff.
Earlier exact-conservation/restoration FAILs remain unchanged. Next stage existing
10k profiles with the same explicit scope, stopping on failure.
[Evidence](evidence/afxdp-background-rx-v1-hardware-2026-10-22/summary.json).


## Non-quiescing three-size10k matrix hardware PASS —2026-10-22

Sequential enp23→21 trials, each10000frames/request10000pps,60/512/1514bytes:
all30000unique test sequences received, no missing/duplicate/reordered/source/
malformed errors; zero foreign RX in these three queue2 captures. Native zero-copy,
generator count/tuple/size/errors and final attached-pool snapshot/ACK PASS.
FPGA checkedEOF deltas17/0/10000,2/0/10000,2/0/10000 respectively; all FPGA causes/
errors/overflows and strict NIC error deltaszero. Additional ingress is unattributed,
not exact total conservation, and absence of queue2 foreign RX does not prove
absence of background on other queues/ports.

Read-only before/after static-policy/profile-hash reviews and independent XDPempty/
PCSready/pktgenabsent checks PASS each trial. Dynamic address/active changes remain
in raw reports, not exact runtime restoration claims. No NM policy/profile, FPGA,
management or Booster changes. Management192.168.2.12UP, allthreeleasesreleased.
Local independent replay verified raw receiver/generator/FPGA/NIC/static results
and all deployed source/binary hashes. No new source changes in this matrix.
Finite one-way scope, not sustained/concurrent/wire-rate/full11/SoC signoff.
Next existing three50k profiles with identical guards, stop on first failure.
[Evidence](evidence/afxdp-background-10k-hardware-2026-10-22/summary.json).


## Non-quiescing three-size50k matrix hardware PASS —2026-10-22

All150000/150000 unique sequences received: each50000frames/request50000pps,
60/512/1514bytes, sequential enp23→21. Foreign queue2 RX4/0/0; FPGA checkedEOF
17/6/50003,1/0/50000,2/0/50000. FPGA cause/error/overflow deltaszero, strict NIC
error/reset checks PASS. Excess ingress remains unattributed. Native zero-copy,
raw sequence/header checks, generator count/size/tuple/errors and final attached
snapshot/ACK PASS. Static-policy/profile-hash and XDPempty/PCSready/pktgenabsent
checks PASS each trial. All source/binary hashes and raw results independently
replayed locally. Dynamic-state reports retained; no exact runtime-restoration
or total-ingress claim, no reinterpretation of earlier quiesced50kFAIL.

No NM policy/profile, FPGA, management or Booster changes. Management.12UP;
allthreeleasesreleased. Finite one-way tests only, not sustained/concurrent/
minimum-frame wire-rate/full11/SoC signoff. Next prepare bounded80k profiles and
controls before staged hardware trials. For1514bytes,80kpps nominally occupies
984.32Mb/s including FCS/preamble/IFG; that is a planned load, not a measurement.
[Evidence](evidence/afxdp-background-50k-hardware-2026-10-22/summary.json).


## Three-size80k profiles and hardware RX PASS —2026-10-22

Added finite min/mid/max80k profiles:80000frames/request80000pps,60/512/1514bytes.
Profile limits (100ksequence cap,nominal<=1s,1GbE overhead bound), all10profile
forwarding and existing executor/failure regressions PASS before deployment.
1514B81275pps is rejected above nominal1GbE;80k nominal984.32Mb/s admitted.

All240000/240000 unique test sequences received in sequential enp23→21 trials.
Foreign queue2 RX4/8/0, FPGA checkedEOF11/6/80006,5/14/80013,1/11/80015.
Zero newFPGA cause/error/overflow and strict NIC errors; nativezero-copy,
generator count/size/tuple/errors,snapshotACK,staticpolicy/profilehash and
XDPempty/PCSready/pktgenabsent PASS. NoNM/FPGA/management/Boosterwrites;
management.12UP,all3leasesreleased. IndependentrawreplayPASS. Operational
source/binary manifest verified; unused remote profile-test script remains
prior7f3015d version, verified separately; new80k tests executed locally.

Pktgen intervals1000048/1000025/1000083us correspond to79996.16/79998.00/
79993.36pps by host elapsed time. For1514B,984.238Mb/s is the wire-occupancy
estimate from this host interval plus FCS/preamble/IFG, **not calibrated wire
measurement**. Finite one-way test; no sustained/concurrent/minframe wire-rate,
exacttotalingress/runtime-restoration/full11/SoC signoff. PriorFAILs retained.
Next offline prepare longer/concurrent tests with coordinated stable snapshots.
[Evidence](evidence/afxdp-background-80k-hardware-2026-10-22/summary.json).


## Concurrent RX barrier model — offline PASS

Pure coordinator protocol for duplex/three-portcycle: all attached readiness,
shared baseline, one generator, all FINISHED, shared final snapshot, boundedACK,
all-member cleanup. Successful topologies and14fault scenarios plus topology/
monotonic-time rejection PASS. This is a protocol model, not a process executor
or concurrent hardware result. NoHWaccess. Current100ksequence cap limits80kpps
to1.25seconds; repeated finite trials are not sustained load.
[Plan](CONCURRENT_TEST_PLAN.md).


## Concurrent shared acquisition — offline PASS

One fresh FPGA capture plus all attached NIC reads implemented and linked to
baseline/final group barriers. Allready/allfinished required before acquisition;
4sRX margin and1sACK reserve enforced, no automatic generator/ACK action. Snapshot
3groups/10faults, phase2groups/6refusals and previous barrier3groups PASS. Partial
failure evidence retained; tools/clocks mocked, no HW access or concurrent process
proof. Next central native process event loop and owned generator/cleanup tests.
[Plan](CONCURRENT_TEST_PLAN.md).


## Concurrent owned process transport — host-only PASS

Nonblocking multi-RX stdout/strict markers/privateACKpipes implemented; ACK gated
by final group snapshot admission. One owned command monitor drains receivers,
rejects cancellation and detects receiver loss while command executes. Five test
groups use real local Python subprocesses (two/threeprivateACK, malformed/duplicate,
partiallaunch/death,TERM/KILL,commandsuccess/cancel/death); two phase regressions
PASS. No NIC/XDP/FPGA access. Process exit is not BPF cleanup signoff. Next full
bounded duplex executor/preflight/generator/raw verdict/independentcleanup wiring.
[Plan](CONCURRENT_TEST_PLAN.md).


## Concurrent lifecycle composition — offline PASS

Composition now covers preflight→ownedRX→sharedbaseline→onegenerator→allFINISHED→
sharedfinal→ACK→rawRX/counters→independentcleanup. Fourgroups/18faults and8generator
negative variants PASS; realtransport5groups andsharedphase2groups PASS. ForeignXDP
never detached; matchingownedleftover canrecover,unknowncleanup retainsleases.
NoHWaccess. No live adapter yet; all-source bank mapping required before physical
run (only enp23→bank2 provenance currently retained for this path).
[Plan](CONCURRENT_TEST_PLAN.md).


## Duplex live adapter and reverse proof gate — offline PASS

Live sanity-only CLI prepared, explicit execute/root/lease/nativehash/current
reverseproof required. Adapter2groups/8faults, lifecycle4groups and proof2groups/
6rejects PASS; tools mocked. Historical bank0-only10k/100k raw captures replayed
with independent generator sourceenp21. Synthetic proof fixtures are not physical
reverse qualification. NoHWaccess. Current reverse sanity must pass before duplex;
CLI rejects absent/invalid/mismatched-pin proof. [Plan](CONCURRENT_TEST_PLAN.md).


## Current reverse PASS / first duplex baseline FAIL —2026-10-22

All3leases: reverse enp21→23 sanity1000frames60B/request1000pps passes raw RX,
sourcebank0,staticpolicy/cleanup and matching nativehash proof replay. Current
reverse mapping established before duplex; same bounded session.

First duplex attempt FAIL_GROUP at shared baseline: three valid/error0 FPGA
packets have link_mask2, not7. The unaffected third link is up; two links associated
with bound AF_XDP receivers are not ready in this window. No generator command/
record exists, no ACKs sent, so this is not a packet-loss result. Both RX children
exit1 after gate rejection/teardown; owned XDP cleanup, finalPCS/staticpolicy and
pktgenabsence PASS, cleanup_errors empty. Management192.168.2.12UP,leasesreleased.
No NM/FPGA/profile/management/Booster writes. Deployed source/nativehashes verified
and raw reverse proof/failure independently replayed locally. Original FAIL kept.

Next offline bounded fresh group-readiness windows inside existing15s receive
window and4s minimum actual generator margin, with no forced readiness and no
retry of invalid/error telemetry. No concurrent forwarding qualification yet.
[Evidence](evidence/afxdp-duplex-v1-hardware-2026-10-22/summary.json).


## Bounded readiness and first AF_XDP duplex hardware PASS —2026-10-22

Offline new readiness3groups PASS (second/thirdfreshwindow,threewindowcap,deadline,
invalidtelemetry/finalnoretry,retainedfirstfailureunchanged); snapshot/phase/lifecycle
regressionsPASS. Sourcec216f21 deployed underall3leases. Fresh reverse-source
1000frame proof PASS before duplex in same session.

Duplex passes1000/1000unique60Bframes in each direction,enp23↔21,request1000pps
per direction. Nativezerocopy/rawsequence/header proof,0missing/duplicate/reordered/
malformed/sourceerrors; foreignRX0/3 reported separately. Generator host intervals
overlap998025us, confirming overlapping generator activity (not hardware timestamps).
One shared FPGA/NIC baseline/final captured while bothRX attached; baseline first
validtelemetry window links notready,secondwindowPASS. Actual4sRXmargin and1sACK
reserve independently rechecked from raw times. FinalACKs delivered,bothprocessrc0.

SharedFPGAcheckedEOF1015/0/1006;zero newcause/error/overflow/NICerrors. Aggregate
excess remains unattributed. Staticpolicy/profilehash/XDPempty/PCSready/pktgenabsent
PASS,management.12UP,leasesreleased. NoNM/FPGA/profile/management/Boosterwrites.
Rawreverse/generator/receiversequences/sharedcounters/staticcomparison/deployed
sourcebinaryhashes replayed locally. FirstduplexbaselineFAIL retained unchanged.

Scope: finite low-rate concurrent bidirectional RX, not full-rate/sustained or
full11/SoC signoff. Next boundedduplex10k profile/admission/failure controls before
raising load. [Evidence](evidence/afxdp-duplex-v2-hardware-2026-10-22/summary.json).


## Three-size AF_XDP duplex10k hardware PASS —2026-10-22

Adapter now admits onlysanity/min-mid-max10k profile tuples; nativecount/size and
generatorcount/size/rate forwarding plus tuple mismatch/higherprofile rejection
controls PASS before deployment. Existing lifecycle/readiness controlsPASS.
Fresh reverse sanity proofPASS underall3leases before sequential duplex cases.

Each direction receives10000/10000unique at request10000pps,60/512/1514bytes;
all60000/60000 acrossthreecases. ForeignRX4/8,3/4,0/1 respectively; sharedFPGA
checkedEOF10008/6/10005,10002/23/10003,10003/3/10003. NewFPGA cause/error/overflow
and strict NIC error deltaszero. Generator overlap999791/999813/999798us confirms
host activity overlap. Baseline settled in windows3/3/2; each prior valid-but-not-
ready window retained. Actual4sRXmargin/1sACKreserve,rawsequence/nativezero-copy,
generatorresults/sharedsnapshots/privateACK/bothnativeexit0 verified independently.

Staticpolicy/profilehash,XDPempty/PCSready/pktgenabsentPASS eachcase. NoNM/FPGA/
management/Boosterwrites;management.12UP,all3leasesreleased. Rawreceiver/generator/
counter/static/timing andsourcebinaryhashreplayPASS. Excessingressunattributed,
dynamicstateexplicit;noexacttotalingress/runtime-restoration/calibratedwire-rate/
sustained/full11/SoCclaim. PriorFAILsretained. Nextofflineboundedduplex50k controls.
[Evidence](evidence/afxdp-duplex-10k-hardware-2026-10-22/summary.json).


## Three-size AF_XDP duplex50k hardware PASS —2026-10-22

Sanity/10k/50k exact duplex tuples admitted; all7native/generatorforward cases,
tuple mismatch and still-excluded80k/unknownprofile controls PASS before hardware.
Lifecycle/readiness regressionsPASS. All3leases/freshreverseproofPASS, then three
cases60/512/1514B50000frames/request50000pps perdirection:all300000/300000unique.
ForeignRX0/2,0/0,0/0; sharedFPGA50015/0/50016,50002/0/50002,50001/0/50001.
Zero newFPGA cause/error/overflow andstrictNICerrors. Hostgeneratoroverlap
999125/999961/999484us; baseline readinesswindow2/2/3. Actual4sRXmargin/1sACKreserve,
rawnativezero-copy/sequence/generatorresults/sharedsnapshots/ACK/rc0 replayPASS.

Staticpolicy/profilehash/XDPempty/PCSready/pktgenabsentPASS;management.12UP,
leasesreleased,noNM/FPGA/profile/management/Boosterwrites. Sourcebinaryhashes and
rawcounter/static/timing independentlyverified. Excessingressunattributed,dynamic
stateexplicit. No calibratedwire-rate/sustained/exacttotalingress/runtime-restoration/
full11/SoCclaim. PriorFAILsretained. Next offline duplex80kcontrols beforeHWincrease.
[Evidence](evidence/afxdp-duplex-50k-hardware-2026-10-22/summary.json).


## Three-size AF_XDP duplex80k hardware PASS —2026-10-22

All10exactsanity/10k/50k/80k duplex profiles forward correctly; tuple mismatch,
unknown/unbounded-profile, lifecycle/readiness controls PASS before deployment.
All3leases/freshreverseproofPASS.60/512/1514B80000frames/request80000pps per
direction:480000/480000unique. ForeignRX0/4,0/1,0/1;sharedFPGA80009/0/80007,
80001/0/80001,80004/0/80002. NewFPGA cause/error/overflow and strictNICerrorszero.
Nativezero-copy,rawsequences,generatorresults,sharedsnapshots/ACK/rc0/marginsPASS.
Baselinewindow3/3/2; all earlier not-ready windows retained.

Hostgeneratoroverlap999996/999995/1000097us. For1514B,hostintervalrates79977.13/
79992.32pps yield estimated984.039/984.226Mb/s including24B/frameEthernetoverhead.
These are host-interval wire-occupancy estimates, not calibrated on-wire rates.
Finite roughly1s duplex percase, not sustained/burst-envelope/smallframewire-rate.

Staticpolicy/profilehash/XDPempty/PCSready/pktgenabsentPASS;management.12UP,
all3leasesreleased,noNM/FPGA/profile/management/Boosterwrites. Sourcebinaryhashes
and rawreceiver/generator/counter/static/timing independentlyreplayed. Excess
unattributed,dynamicstateexplicit;noexacttotalingress/runtime-restoration/full11/
SoCclaim. PriorFAILsretained. Nextoffline3-portcycle/soakcontrols beforeHW.
[Evidence](evidence/afxdp-duplex-80k-hardware-2026-10-22/summary.json).


## Three-port cycle adapter / first hardware watchdog FAIL —2026-10-22

Cycle sanity-only adapter added over shared live operations; exact topology
23→21→25→23, banks2/0/1. Mockedcyclepreflight/native/generator topology andsanity
caps PASS; syntheticcyclelifecycle andduplex/proofregressionsPASS beforehardware.
Independent third-source enp25→23 sanity1000frames60B/request1000pps passes raw
bank1/sequence/static/cleanup/nativehash review. Freshreversebank0 proof alsoPASS
in same all-three-lease session, beforecycle.

Firstcycle FAIL_GROUP: baselinepassed, then owned generator wrapper hit2s timeout
(rc−15). Allthree generator records show1000frames/errors0 andownedmoduleunloaded,
but timeout remainsfatal: no accepted final sharedsnapshot/ACK/rawRX verdict.
This is not a lossless cyclePASS or a measuredpacketloss result. Both/thirdRXexit1
after aborted gates; all3XDPempty/finalPCS/staticpolicy/profile/pktgenabsencePASS,
cleanup_errors[]. Management.12UP,leasesreleased,noNM/FPGA/profile/Boosterwrites.
Sourcebinaryhashes/rawproofs/generatorparser/failure status independentlyreplayed.

Nextoffline inspect boundedwatchdog envelope (setup/generation/postreads/cleanup)
against existing3sgeneration+1sdrain allowance. Keep15sRX/4smargin and all timeout
rejections; no automatic retry or reinterpretation of thisFAIL.
[Evidence](evidence/afxdp-cycle-v1-hardware-2026-10-22/summary.json).


## Three-port cycle sanity PASS —2026-10-22

Cycle23→21→25→23 passes all three simultaneous1000-frame streams (60B without
FCS, requested1000pps each), total3000 unique tagged sequences. Native AF_XDP
zero-copy, final attached snapshots/ACKs, FPGA/NIC error checks and cleanupPASS.
Foreign RX7/2/9 is explicitly separated; aggregate FPGA ingress1015/1013/1014
includes unattributed background traffic. Host generator overlap997953us.

The cycle command watchdog is now3s, duplex remains2s. Admission requires actual
remaining RX time >= command timeout +1s drain;15s receive windows unchanged.
Whole command took2.0208771s, with8.687203549s remaining at admission. Timeout
still rejects the run; original cycle-v1 watchdogFAIL is retained. Budget,
cycleadapter, duplexadapter and lifecycle controls:10 tests PASS.

Fresh third-bank and reverse mapping proofs, source/native hashes, raw RX reviews,
generator records, static policy/profile hashes and timing barriers independently
replayed. All3XDPempty/PCSready/pktgenabsentPASS;management192.168.2.12UP and all
three leases released. No NM/FPGA/profile/Booster writes. This finite sanity test
is not calibrated wire-rate, sustained load, total-ingress conservation, dynamic
runtime restoration, full11-port or SoC qualification. Next: offline admission
and negative controls for three-size10k cycles before a bounded hardware trial.
[Raw evidence and summary](evidence/afxdp-cycle-v2-hardware-2026-10-22/summary.json).


## Three-size 10k three-port cycle PASS —2026-10-22

Cycle23→21→25→23 passes60/512/1514B (withoutFCS),10000frames per stream at
requested10000pps, three concurrent streams in each case:90000 unique test
sequences total. Native AF_XDP zero-copy, exact test sequence/header checks,
FPGA/NIC error checks, collective attached final snapshots and ACKs allPASS.
Foreign RX (21/25/23)8/5/13,0/1/1,0/1/1; FPGA ingress(bank0/1/2)10013/10014/10006,
10003/10001/10002,10003/10003/10002. Background excess remains unattributed.
Host generator overlap999768/998950/999776us, wholecommand2.064347/2.063985/
2.064504s within unchanged3s cycle watchdog and15sRX. Eleven offline controls
PASS, including profile/topology/value rejections and lifecycle failures.

Fresh third-bank/reverse proofs, source/native hashes, raw RX/generator/static
policy/profile hashes and timing barriers independently replayed. All3XDPempty,
PCSready,pktgenabsentPASS; management192.168.2.12UP, threeleasesreleased. No
NM/FPGA/profile/Booster writes. Roughly1s finite cases; no sustained/calibrated
wire-rate/total-ingress/runtime-restoration/full11/SoC claim. PreviousFAILs retained.
Nextoffline50kcycle admission/negativecontrols before another boundedHW window.
[Evidence](evidence/afxdp-cycle-10k-hardware-2026-10-22/summary.json).


## Three-port 50k cycle: two sizes PASS, maximum-size admission FAIL —2026-10-22

60/512B (withoutFCS),50000frames per stream at requested50000pps, three
concurrent streams each:300000 unique test sequences PASS. NativeAF_XDPzero-copy,
sequence/header/RX checks, FPGA/NIC error deltas, final attached snapshots/ACKs
and cleanup PASS. ForeignRX(21/25/23)8/3/11 and0/0/0; FPGA ingress(bank0/1/2)
50013/50015/50006 and50002/50001/50003. Excess background remains unattributed.
Host generator overlap1000000/999972us, wholecommand2.078111/2.071779s.

1514B case FAIL_GROUP before generator: valid fresh baseline telemetry link masks
0/0/0, then6/6/6, then6/7/7 across three3s windows. All packets must show7;
last two ready packets do not waive the earlier6. No generator launched, no ACK,
no1514B50k forwarding or packet-loss verdict. Final PCS ready/staticpolicy/profile
hashes/XDPempty/pktgenabsence PASS,cleanup_errors[]. No new error inferred from
the pre-existing absolute bank1 overflow counter1. Allthree leasesreleased,
management192.168.2.12UP,noNM/FPGA/profile/Boosterwrites.

Elevenoffline controlgroupsPASS, freshthird/reverseproofs and source/nativehash,
raw RX/generator/timing/staticpolicy reviews independently replayed. PriorFAILs
retained. Finite1s cases, no sustained/calibratedwire-rate/full11/SoC claim.
Nextoffline inspect AF_XDP attachment/link recovery and receive-deadline scheduling;
retain whole-window readiness and current deadlines, noautomatic retry/80k escalation.
[Evidence](evidence/afxdp-cycle-50k-hardware-2026-10-22/summary.json).


## Cycle link-settling analysis and offline candidate —2026-10-22

Retained max-50k readinessFAIL remains unchanged: fresh linkmasks[0,0,0],
[6,6,6],[6,7,7]. Window starts0/3.128210/6.247780s after firstbaseline; first
baseline begins0.125771s after earliest inferred RXstart (native deadline−15s).
The15sRX deadline minus4s generation/drain reserve cannot fit a fourth complete
3s window. Link recovery is observed; this trace does not prove the driver,
PHY or PCS rootcause. Historical bank1 overflow1 is not a new measured error.

Offline candidate adds cycle-only20sRX and maximumfour fresh baselinewindows.
Duplex remains15s/threewindows. Every accepted window still requires alloriginal
samples linkmask7, validcounter schema/generation/error checks and attached RX.
Actualearliest deadline−4s remains enforced; generator3s plus1s drain, final10s
ACK lifecycle unchanged. Native>15s is allowed only with validated privateACKpipe,
capped20s. No extra ports/rates/queues/NM changes or arbitrarydurationoverride.

20Python testgroups and3native controlcommandsPASS (durationbounds/descriptors,
sequenceclassification, ACKgate). Model replays allthree retained mixedwindows
and rejects them unchanged. A synthetic fourth cleanwindow fits20s; permanent
notready/invalidtelemetry/insufficientmargin/duplexfourwindows stillreject. This
syntheticwindow is not a physical observation. Newbinaryhash/build/sourcepins
recorded; candidate NOT_DEPLOYED. NoSSH/UART/NIC/FPGA access thisturn.
Nextall-three-lease deploy matching pinnedprobe/Python, freshmappingproofs then
onebounded max-50k trial; no80kescalation. HistoricalFAILsremain retained.
[Analysis](evidence/afxdp-cycle-settling-offline-2026-10-22/analysis.json).


## Cycle20 maximum-size50k hardware PASS —2026-10-22

Pinned cycle20 nativeprobe13adc82d99fe5c300d6aa7eec8c1775987fb4e5175a213054f670056cf3a7f8d
and matchingPython deployed under allthreeleases. Freshthird-bank/reverseproofs
PASS. Threeconcurrent1514B streams50000frames/request50000pps each:150000unique
sequence/header RXPASS, nativezero-copy, FPGA/NICerrordeltas0. ForeignRX(21/25/23)
8/2/10; FPGAingress(bank0/1/2)50008/50011/50006, excessunattributed. Hostgenerator
overlap1000058us, wholecommand2.014462424s within3s; remainingRX10.511479054s at
commandadmission. Selectedthirdbaselinewindow fullyready. FourthwindowwasNOT
needed/exercised; thisPASSdoesnot establish fourth-windowphysicalrecovery or
prove the cause of priorFAIL.20sRX explicitlyused, finalsnapshot/ACKPASS.

Source/nativehashes, freshproofs, rawRX/generator/timing/staticpolicy/profilehashes
independently replayed. XDPempty/PCSready/pktgenabsentPASS,cleanup_errors[],
mgmt192.168.2.12UP,allthreeleasesreleased. NoFPGA/NM/profile/Boosterwrites.
Earliermax50kFAILretained, not relabelled. Togetherwith earlier60/512B50kpasses
allthreesizes now have finite cyclequalification across separate runs/probe
versions. Not sustained/calibratedwire-rate/full11/SoCsignoff. Nextoffline80k
cycleprofile controls before another boundedHWwindow.
[Evidence](evidence/afxdp-cycle20-v1-hardware-2026-10-22/summary.json).


## Three-size80k concurrent cycle PASS —2026-10-22

Cycle23→21→25→23, threeconcurrent streams80000frames/request80000pps each,
60/512/1514BwithoutFCS:720000unique sequence/headerRXPASS. Samecycle20nativepin,
20sRX/max4freshwindows, generator3s+drain1s and finalACK unchanged.20offline
controlgroupsPASS beforeHW. Freshthird/reverseproofs/source/nativehashes and raw
RX/generator/timing/staticpolicy independently replayed. NativeAF_XDPzero-copy,
FPGA/NICerrordeltas0, finalattachedsnapshots/ACK and cleanupPASS.

ForeignRX(21/25/23)0/0/0,0/1/1,0/1/1; FPGAingress(bank0/1/2)80002/80002/80002,
80005/80003/80005,80005/80004/80003; backgroundexcessunattributed. Hostgenerator
overlap999950/1000012/992353us.1514B per-source hostinterval79978.166/79990.321/
79995.680pps =>estimated984.051/984.201/984.267Mb/s including24B/frame overhead.
Hostestimates are not calibrated on-wire rates. Approximately1s cases only,
not sustained/min-frame wire-rate/full11/SoC qualification. All3XDPempty/PCSready/
pktgenabsent/staticpolicy/profilehashPASS,cleanup[],mgmt.12UP,allleasesreleased;
noNM/FPGA/profile/Boosterwrites. PriorFAILsremainretained.
Nextoffline bounded sustained-load design; retain sequencecount/deadline/cleanup
bounds, no unrestricted count/rate override.
[Evidence](evidence/afxdp-cycle-80k-hardware-2026-10-22/summary.json).


## Ten-second sustained candidate contract and bitmap —2026-10-22

Offline closed profilemax-80k-10s defines800000frames1514B/request80000pps per
source, threeconcurrent sources/2400000total, nominal10s. Candidate35sRX,
maxfour3s baselinewindows+2s modeledoverhead,12s whole-generator watchdog+1s
reserve, final9s snapshot/10sprivateACK. Generation admission uses allthree
actual integer RXdeadlines, earliest remaining>=13s. Constant984320000b/s is
requested wire-occupancy arithmetic, not a measurement. No hardwareCLI enabled.

Host sequence scorer now uses bitset within the same100001-byte array instead
of onebyte persequence. Explicit sequence_init_sustained API admits exactly
800000frames1514B; legacy sequence_init limit remains100000. Exact800000 receive,
missing/duplicate/reorder/range/legacyboundary testsPASS, includingASan/UBSan.
26Python groups+3nativecommandsPASS; candidate nativeprobe builds Werror and
selftests. LiveCLI still rejectscount>100000 andprivateACK duration>20s; generator,
review and existingprofiles unchanged. No deployedprobe or FPGA changes.

This is an offline contract/scorer candidate, not a10s physical test or production
integration. Remaining explicit work: closednativeCLI tuple, generatorlimit,
profile-specific liveRX35s/watchdog12s/baseline13sreserve, scopedlongreview and
negative/lifecycle/deadline/cleanup controls/newpins. NoHW/SSH/NIC/UARTaccess.
[Plan and remaining integration](evidence/afxdp-sustained-offline-2026-10-22/plan.json).


## Closed sustained lifecycle integrated offline —2026-10-22

Explicit max-80k-10s cycleCLI now wires fixed800000frames1514B/request80000pps,
35s nativeRX/privateACK/queue2. Legacy native count100000 and gated20s/ungated15s
limits remain unless the exact sustained tuple is selected. Generator requires
explicitprofile/exactcyclepair/values; longcounts rejected in legacy mode.
Liveadapter reserves13s before baseline deadline and rechecks actualearliestRX
before12s whole-generator command+1sdrain. Maxfourfresh3swindows, alloriginal
samplesmustshowlink7. Finalsnapshot9s/privateACK10s unchanged. Separatefixed800000
review leaves legacy100000 reviewcap intact. No arbitrary counts/rates exposed.

34Pythongroups,2CLI dryruns,4nativecontrolsPASS, ASan/UBSanPASS. Includes modeled
longsuccess,17failuremodes,timeout/interruptionnonwaiver, strictgenerator/receiver
tuples,13sactualdeadline rejection, final/ACK/ownership/cleanup failures and
legacyregressions. Newnative/sourcepins recorded, NOT_DEPLOYED at thischeckpoint.
Physical10sNOT_RUN. Nextallthreeleasesmatchingdeploy/freshproofs/oneboundedtrial.
[Build/controls](evidence/afxdp-sustained-integration-offline-2026-10-22/build.json).


## Ten-second concurrent maximum-size trial FAIL —2026-10-22

Integratedpinnednative600a36aaec1e2c18cea60a08c7355e94feac412986af193d857455774ed93267
and matchingPython deployed underallthreeleases after34offlinegroups/2dryruns/
4nativecontrolsPASS. Freshthird/reverseproofsPASS. Threeconcurrent1514B streams,
800000frames/request80000pps each,10.000171scommon hostgeneration overlap.
All3generatorrecords800000/errors0 andwholecommand11.077040427s<12sPASS.

TrialFAIL_GROUP: rawreceivers expected800000 each, missing2/5/3 on21/25/23,
unique799998/799995/799997. Correspondingsourcebanks2/0/1 FIFOoverflowincrements
2/5/3 exactlymatch missingcounts. FPGAchecked_eof delta(bank0/1/2)800014/800021/
800016, FIFOoverflow5/3/2; PHY/CRC/revertincrements0. Nativezero-copy/statistics
valid, malformed/dropped/invaliddesc/ringfull0; NICerrordeltas0. Foreign8/2/10.
Strong evidence of FPGA bufferingloss, not proven exactpacket attribution/rootcause.
Review raises Incomplete receiver lifecycle because nativeexit1; independently
retained raw records expose actualmissingframes and overflow. Not a PASS.

Hostinterval79998.632/79998.104/79997.648pps correspondsestimated984.303/984.297/
984.291Mb/swith24Boverhead, not calibrated wiremeasure. Source/nativehashes,
proofs/generator/deadline/staticpolicy/profilehashes/knownFAIL independently
reviewed. AllRXfinished/ACKed; all3XDPempty/PCSready/pktgenabsentPASS,cleanup[],
mgmt.12UP,allleasesreleased,noNM/FPGA/profile/Boosterwrites. No retry.
Nextoffline trace actual SRAMgateware ingressFIFO/backpressure and sustained-drop
mechanism before any changedbitstream or physicalretry. Priorpasses/failures retained.
[Raw failure and analysis](evidence/afxdp-sustained-v1-hardware-2026-10-22/summary.json).


## Ingress overflow source audit / comparison TB prepared —2026-10-22

Fourcurrentfiles switch_system/switch_core/switch_port_rx/fifo_packet match loaded
panel3W8 source snapshot byte-for-byte (pinnedbitstreamd1ac47f...). Diagnosticbit4
is RXdomainfifo_packet.in_overflow→wr_ovrflow. It fires once at rejected valid
framecommit when data safety or packetmetadata safety fails; it is notbytecount,
CRC or outputqueue telemetry. Activeinput2KiB/16descriptors/1→8B/125MHzcore,
precommitoff. Freecredits return via sync_toggle2pulse every32internal8Bwords
(256B); quantizedcreditlatency/service stalls matter beyond meanbitrate.

Prepared actualfifo_packet TB withparallel2/4KiB variants, phaseoffset125MHz
clocks, two1518B frames whileoutputheld, then drain andthirdframe recovery.
Scoreboardchecks bytes/frame length/commit/dropcounts. Expected2KiB one drop,
4KiB zero is NOT YET OBSERVED. Syntheticheldoutput is mechanism test, not actual
10s hardware rootcause or proof that4KiB fixes it. NoFIFOsize change made.
Resource/timing impact must be measured before anycandidatehardwareload.

RemoteDell sync waited behind sharedbuildlock; only own pendingprocessgroup
cancelled, no simulationstarted, local heavybuild notused, otherjobsuntouched.
NoEKF/Kasli/UART/NIC access. NextretryDell sync/sim whenbuildleaseavailable,
then fullcore timing/background regression beforechanginggateware.
[Analysis](evidence/ingress-fifo-analysis-2026-10-22/analysis.json).


## Actual FIFO2/4KiB simulation PASS; fullcore async candidate pending —2026-10-22

Dell sharedlease GHDL LLVM with actual7-seriesUNISIM (nofastRAM) completes
 ingress_fifo_capacity_tb at53896ns. Under deliberately heldoutput,2KiB rejects
second1518Bframe once;4KiB retains both. Byteexactpayload/length, drain andthird
frame recoveryPASS. This controlledunit result doesnot reproduce the hardware
10s loss or establish4KiB as its fix. NoKasli/EKF access or FPGA changes.

Prepared fullcore switch_ingress_clock_tb: threeRXdomains nominal125MHz with
±50ppm and1nsphase steps,256largeframes/source in ring, CRC-valid fixtures,
per-outputbyte/count scoreboards, CPUdisabled. FIFOsize generic defaults2KiB,
selectable4KiB forsimulation. Nofunctionaldefaultsize change. Pythonfixture
CRC/length/source/destinationvalidationPASS; fullcoreHDL NOT_COMPILED/NOT_RUN.
NoPCS/GT model or backgroundmix; evenaPASSwouldnotprove physicalcause/timing.

SecondDellsync queued behind another sharedbuildjob; only own pendinggroup
1164229cancelled. Otherjobsuntouched, nolocalheavybuild. Nextretryfullcore2/4KiB
simulation whenDellleasefree; preserve firstfailure, then add actualstall/
backgroundanalysis before changedbitstream or resource/timingclaims.
[Result and pending work](evidence/ingress-fifo-simulation-2026-10-22/summary.json).


## Fullcore independentRX-clock attempts incomplete —2026-10-22

FirstGHDL compileFAIL retained: VHDL93 rejects nonstatic tx_clk aggregate;
replacedbyexplicitvector signal. Fixedtop compiled, actualUNISIM execution
manuallystopped afterseveralminuteswithoutcompletion; noforwardingverdict.
FreshDell wordRAM-vs-UNISIM validationPASS. Functional2KiB/256frames attempt
hit180swalltimeout, then explicit16frame diagnostic hit120s. Neitherhascompletion
marker/PASS.4KiBfullcoreNOT_RUN. ExistingdriverrawsummaryIN_PROGRESSwithrc124
is retained; top-levelanalysisclassifiesINCOMPLETE, futuredriverstatus fixed.

Separatelycached2KiB modelrun to1us stop-time completedrc0: simulatedtime advances,
not evidence of forwarding/no-loss. AllownedGHDL processes stopped and buildleases
released. AddedSIGTERM ownedchildgroup cleanup tosimrunner; twoofflinecontrolsPASS.
NoKasli/EKF/UART/NIC/FPGAaccess. Hardware10sFAIL remains unchanged.

Warmup/scorebegin/every16sent progress reports prepared AFTER attempts, not yet
compiled/run. CompiledpriorTB fetched andhashed separately. NextboundedDell
progress/costdiagnostic before morefullruns, then complete2/4KiB comparison.
Do not infer hardwaredeadlock or successfulbufferfix from runtimecaps.
[Evidence and scopes](evidence/ingress-clock-simulation-2026-10-22/summary.json).


## Fullcore bounded asynchronous count/payload comparison PASS —2026-10-22

Progressprobes isolate simulatorcost: cachedfunctional1us0.525s,20us27.018s;
allthreewarmupscomplete at~13.61us. This is computationcost, not observedtestdeadlock.
Changed simulation-onlysmallSelectRAM model to sharedvariableword storage with
100ps delayedcommit token, retaining registeredread/SIMTEST behavior. FreshDell
GHDL-LLVM comparison vsactualUNISIM AW1..7/512writes/independentclocks and
SIMTEST/TRIPORTvariantsPASS. Same20usprofile1.886s, observed14.32xspeedup.
These walltimes are simulatorprofiles, not FPGA frequency/resource measurements.

Then cached functionalfullcore64frames/source runs,2/4KiB variants inparallel
underoneDelllease, bothcompletePASS: each3outputs64frames andcorrectpayload/FCS.
3independentRXclocks±50ppm/phaseoffset,8B125MHzcore,CPUdisabled. Model/sourcepins
and rawlogs retained;3ownedprocesscleanup testsPASS. Both~179swallobserved,
within180s perprocesslimit. Prior256/16frameoldmodeltimeouts retained unchanged.

Explicitlimits: repeatedidenticalfixture per source, count/payload oracle only;
no per-frameuniqueID proof, no completed256framecoverage, no backgroundmix or
occupancyinstrumentation. This doesnot reproduce10physicaldrops or prove4KiB
fixes them. Defaultinput remains2KiB; noFPGA/NIC/UART/boardaccess or programming,
nochangedresource/timingreport. Allownedprocessesfinished/buildleasereleased.
NextuniqueIDs/CRCscoreboard, thenbackgroundmix/stall/occupancydiagnosis beforeHWretry.
[Evidence](evidence/ingress-clock-optimized-2026-10-22/summary.json).


## Tagged fullcore2/4KiB sequence/payload/FCS comparison PASS —2026-10-22

Replaced repeatedfixtures with source+8bitsequence identities and compactCRCtable
(all768source/tagframefixtures checked independently forCRC/identity/length).
Scoreboard rejects duplicate, missing/out-of-order tag, unexpectedtag, payload,
FCS or length mismatch. Separate negativecontrol sends validCRCduplicate0
instead of1; exact Duplicate sequence detected assertion at130028ns, expected
rc1 proves oracle rejection. It is not a DUTfunctionalFAIL waiver.

FreshsharedRAM-vs-UNISIM validationPASS, then both2/4KiB configurations complete
64frames/source×3sources=192uniqueidentities each, correctorder/payload/FCS,
no missing/duplicates. 3RXclocks±50ppm/phase,8B125MHzcore,CPUdisabled;~180s
observed percase within240s caps. Earlier untaggedresults andtimeouts retained.
Twofixture/fourownedprocess controlsPASS. Setup/negativecontrol subprocesses
also routed through ownedcleanup afterrun; completedsetuphandles cleared before
caseindexing. That controllercleanupfollowup is not a repeatedHDLrun claim.

NoKasli/EKF/UART/NIC/FPGA actions; allownedsim processesfinished/buildleasereleased.
This is boundedfunctional64framecoverage, not actual10srootcause, physicalPCS,
resource/timing or4KiBfixproof. Default2KiB remains unchanged. Nextbounded
backgroundmix and simulatedFIFOoccupancy/readstall diagnosis beforeHWretry.
[Rawresults and audit](evidence/ingress-clock-tagged64-2026-10-22/audit.json).

## Passive FIFO observer baseline — 2026-10-23

GHDL LLVM on Dell, isolated cached functional-model library, 3 MAC inputs plus
CPU disabled; W8 core125MHz, independent RX clocks ±50ppm. Target FPGA
XC7A200TFFG1156-3; no synthesis/implementation or hardware access in this run.
Both 2/4KiB ingress configurations PASS: 16 unique maximum-size frames/source,
48 scored frames/case, exact ordering/payload/FCS and completion assertions.
Observed wall times 45.93/44.11s (120s bounds). Six actual observed FIFO instances
per case include all three inputs and three outputs. No overflow reports.
Largest completed ingress read stall380cycles=3.04us at125MHz. Largest reported
committed credit usage220×8=1760bytes on each input in both cases; this is a
threshold sample, not exact occupancy maximum; pending words excluded and credit
returns quantized. Observations include warmup. This does not reproduce the
physical sustained losses or demonstrate that4KiB fixes them.

Initial full-entity clone failed elaboration due invalidated dependencies;
architecture-only same-name clone failed linking due duplicate object symbols.
Both raw failures retained. Distinct observed architecture resolves cached entity
identity and symbol conflicts without modifying production RTL. Functional RAM
model reuses prior UNISIM validation, not a fresh comparison in this run.
Three observer controls, two summary controls, two fixture controls and four
existing owned-process controls PASS. No Kasli/EKF actions, all owned simulations
finished and Dell build lease released. Next: bounded broadcast burst mixed with
uniquely tagged unicast before any physical retry.
[Logs, source pins and observation summary](evidence/fifo-observer-baseline-v3-2026-10-23/audit.json).

## Bounded broadcast burst with concurrent unicast — 2026-10-23

GHDL LLVM on Dell, isolated cached functional RAM library; 3 physical MAC
interfaces plus disabled CPU, W8 core125MHz, independent RX clocks ±50ppm.
Target XC7A200TFFG1156-3, simulation only: no PCS/resource/timing or HW result.
A separate scoreboard collects complete frames and checks unique sequence,
ordering, exact length/payload/FCS separately for unicast and broadcast.
The baseline without broadcasts PASS (48 unique unicast frames). A deliberate
valid-CRC duplicate broadcast is rejected by the exact expected assertion,
rc1, proving the new broadcast oracle; this is an expected negative control.

Both 2/4KiB mixed cases PASS, 43.96/44.14s observed wall time under120s limits.
Each source sends16 maximum1518B frames, with25 additional idle RX cycles per
main frame (1563cycles/frame, approximately79,974fps). Source0 inserts six64B
broadcasts after main frame8, with12cycle IFG. Each mixed case delivers all48
unicast frames and12 broadcast copies (six each outputs1/2); output0 receives
no broadcast reflection. The short burst can transiently oversubscribe output2;
100us drain is allowed. This is not a sustained line-rate result.

All six observed FIFOs reported no overflow. Largest reported ingress committed
credit usage220words×8=1760bytes and largest completed read stall380cycles
(3.04us) are unchanged in both cases and in the no-background baseline.
These threshold samples include warmup, exclude pending words and are not exact
occupancy maxima. No reproduction of the physical10s losses; no evidence that
4KiB is required or fixes them. Production RTL/default2KiB and Kasli unchanged.
Prior UNISIM validation is reused, not rerun. Nine local controls PASS (two
background fixtures, two owned cleanup, three observer, two summary).
All owned processes finished and build lease released. Next extend bounded
coverage to mixed frame lengths/phase offsets before any physical retry.
[Raw logs, source pins and observations](evidence/ingress-background-v1-2026-10-23/audit.json).

## Mixed frame lengths/phase matrix — 2026-10-23, incomplete FAIL

GHDL LLVM on Dell, private cached functional RAM library; source c75f796.
Target XC7A200TFFG1156-3, 3 MAC inputs + disabled CPU, W8 core125MHz;
lengths64/65/512/1518B includeFCS, phase0. Compilation/elaboration PASS, but
first negative-control case returned1 for **Unexpected unicast length** on
output2 at101996ns (8.786s observed wall time), rather than expected duplicate
rejection. Controller stopped correctly: all normal matrix cases NOT_RUN.
This is neither a successful negative control nor proof of a particular DUT bug.

v2 adds sequence, observed/expected lengths and sourceMAC last byte to that
assertion, preserving traffic and production RTL. Followup NOT_RUN because Dell
was occupied by another thread's ZC706 build. Only own pending sync285281 was
cancelled; unrelated job untouched. Two fixture controls covering768 tagged
frames/CRCs/lengths PASS; Python syntax PASS. No hardware actions.
Next inspect v2 diagnostics before changing scoreboard assumptions or RTL;
initial learning/unknown-unicast flooding remains an unproven possibility.
[Preserved failure and exact executed source pins](evidence/ingress-lengths-v1-2026-10-23/audit.json).

## Mixed-length FDB diagnostic — 2026-10-23

Still **functional FAIL**, not resolved. Expanded v2 log identifies output2's
unexpected frame as64B/sourceMAC ending1 (input0), rather than expected65B/source
ending2 (input1); no demonstrated truncation of the expected frame. Adding50us
warmup delay in v3 does not alter the failure; all normal matrix cases NOT_RUN.

Passive MAC lookup observer, no deliberate duplicate: accepted writes for
port1/MAC ending2 @52620ns, port2/ending3 @53172ns, port0/ending1 @64228ns.
Port0/ending1 subsequently hits; port1/ending2 subsequently misses @101292ns.
This suggests examining FDB entries/indexing/replacement; precise cause unproven.

Same assertion @101996ns reproduced with accelerated RAM (8.658s) and original
Xilinx dpram architecture/UNISIM small SelectRAM (156.710s under180s cap).
Reference architecture body byte-exact with upstream apart from architecture
name. Large RAM uses upstream infer model. Wrapper success means diagnostic
reproduction, **not switch PASS**. Pure accelerated-RAM explanation insufficient.
GHDL LLVM on Dell, private libraries, target XC7A200TFFG1156-3;3 MAC+CPUdisabled,
W8 125MHz, mixed lengths64/65/512/1518B, phase0. No resource/timing measurements.
Eleven local controls PASS. All owned jobs finished; no hardware actions.
Next trace FDB allocation/key writes and reads before changing production RTL.
No established relation to physical10s losses.
[Original-model comparison, pins and raw logs](evidence/ingress-mac-trace-unisim-v1-2026-10-23/audit.json).

## FDB allocation diagnosis and test-only WRAP candidate — 2026-10-23

Passive TCAM trace: distinct MAC endings2/3 accepted at52620/53172ns both request
slot0; next ending1 uses slot2. The second write evicts the first despite free
slots. Code inspection: PLRU p_out samples old wr_count into bufidx on acceptance,
then increments count; next queued cfg_valid freezes this stale recommendation
through tcam_core repl_hold. This explains the premature eviction in this test.
Detailed trace uses functional RAM; the forwarding symptom was independently
reproduced with original Xilinx/UNISIM in the previous run.

A **test-only** switch_core architecture explicitly selects existing SatCat5
TCAM_REPL_WRAP, with cyclic insertion replacement instead of PLRU. No production
RTL changes. Both2/4KiB and bothRXphase sets PASS with mixed64/65/512/1518B frames,
48 unique unicast+12 broadcast copies/case, no added warmup delay, no observed
FIFO overflow. Intentional duplicate correctly rejected. Cases27.26–27.48s under
120s bounds. Completed ingress stall maxima201cycles phase0/202cycles phase1.
Twelve local controls PASS. GHDL LLVM functional RAM, private library on Dell,
3MAC+CPUdisabled, W8 core125MHz, target XC7A200TFFG1156-3. No resource/timing/HW
measurement, fresh UNISIM candidate validation or physical loss attribution.
All owned jobs completed, no board access. Next full64-entry fill/update/eviction
regression before production policy selection and synthesis/implementation.
[Candidate logs and pins](evidence/ingress-lengths-wrap-v1-2026-10-23/audit.json),
[allocation trace](evidence/ingress-tcam-trace-v1-2026-10-23/audit.json).

## Full64-entry cyclic FDB regression — 2026-10-23

PASS functional RAM1.021s and original Xilinx/UNISIM small SelectRAM17.085s,
120s bounds; both complete48172ns. GHDL LLVM, isolated cached libraries on Dell,
48-bit MAC/2-bit port/64-entry table at125MHz, target XC7A200TFFG1156-3.
64 continuous-valid writes allocate0..63; all keys/payloads retained. Key17
updates payload without consuming a slot.65th/66th keys evict1/2, retain3..64
(including updated17), new keys readable and pointer2. PLRU expected control
rejects second insertion slot0,0.188s. Original RAM architecture body verified.

Production switch_core now explicitly selects TCAM_REPL_WRAP. Exact architecture
body comparison with previously simulated four-case candidate PASS; only one
production generic mapping added. No new-policy resource/timing or physical test
claim. Old bitstream remains on board. Aging and broader project requirements
still pending; physical sustained FIFO losses remain a separate unresolved issue.
All owned jobs finished, no board actions. Next synthesis/implementation and
resource/timing comparison before physical regression.
[Raw logs, checks and source pins](evidence/fdb-wrap-capacity-v1-2026-10-23/audit.json).

## Cyclic FDB three-SFP synthesis/implementation — 2026-10-23

Revision ae79f9c,215 frozen inputs verified,Vivado2025.2 on Dell4threads,
xc7a200tffg1156-3. Synthesis and route complete; fresh checkpoints and driver
completion guard PASS. Measured routed7098LUT/12171FF/7BRAM/0DSP,3GTP/19BUFG/6PLL.
Setup+0.114ns/hold+0.075ns,12 asynchronous Gray groups/physical bounds and exact
CDC endpoint review PASS. DRC noError/CriticalWarning; warnings retained.
Offline qualifier PASS,19 remote/local artifact hashes match. No bitstream or
hardware action. First service-run attempt was interrupted before synth checkpoint;
its reported exit0 was rejected, raw evidence retained. Retry used maintained SSH,
shared build lock, signal failure trap and mandatory fresh-checkpoint checks.
All jobs finished and build lease released. Next full11+CPU measurements for the
new policy, then gated bitstream/hardware regression under board leases.
[Measurement state](evidence/panel3-switch-wrap-v2-2026-10-23/build_state.json).

## Cyclic FDB full11+CPU post-route audit — 2026-10-23

Vivado2025.2,Dell4threads,xc7a200tffg1156-3,revision81b6467. Whole subsystem
11physical1000BASE-X+logicalCPU,W16 sys125MHz,2KiB ingress/4KiB egress.
Routed32279LUT/47066FF/24BRAM/0DSP,11GTP/22BUFG/7PLL/6MMCM,within50% logic/memory
caps. Setup+0.336ns/hold+0.043ns,pulse+2ns,zero failing/unclocked/unconstrained
internal endpoints and routing-error nets.48Gray bounds/ignored-exception audit
and global sys-clock wiring PASS. Initial3 unreviewed reset paths retained;
read-only routeDCP audit and exact endpoint/chain/cone review PASS,7 local
positive/mutant review controls PASS.21+3 remote/local artifact hashes match.

Final PASS_INTERNAL_BENCHMARK_NOT_BOARD_SIGNOFF. NSTD/UCIO criticals,70input/
45output missing boundary delays retained,not waived. No full11 bitstream or
hardware I/O. Four-core RISC-V not included. Own jobs completed/build lock released;
other thread was allowed to finish before the read-only audit. Physical sustained
FIFO losses remain unresolved. Next qualified three-SFP bitstream/locked physical
functional regression;full11 final boundary/SoC integration still pending.
[Raw reports and state](evidence/full11-wrap-v1-2026-10-23/build_state.json).

## Cyclic-FDB panel physical regression — 2026-10-23

PASS three-SFP hardware:24/24 low-rate broadcast/unknown/learned cases,
576/576 exact ordered finite3stream burst frames +3broadcast priming.0socket drops.
FPGA burst valid ingress deltas194/193/194;CRC/PHY/revert/FIFOoverflow deltas all0.
Fresh KD02 telemetry/linkmask7 before/after. Candidate SHA468e887c74a4c1ee003b0aab38f38164a7b03ba9df931fe87b063791a789c6ce retained in SRAM.
JTAG13636093,EKFUSB1-1,three inventoried I210s;all3shared leases held for every
program/UART/I2C/traffic action,root helpers verify inherited exact board lease.

Initial runtime UART silent,known-golden SRAM reload restored telemetry but PCS0.
PCA9539 output/direction allFF;permitted masked SFP0..2 enable/SFP3disable restored
linkmask7 before candidate load. No service/other-bit/Si/Flash/OTP/NM changes.
Earlier rejected windows/import failure retained. Host FTDI initialization was
needed:standalone cold-boot startup is NOT proven. Existing golden/candidate
route/simulation gates preceded program;no hardware beyond approved threeSFP.
All own sockets/processes/leases released. Not1Gb/s or congestion/CRC-injection
qualification,not proof of fixing physical10s FIFO losses. Next bounded-load
qualification after fresh mapping proofs;autonomous SFP startup remains open.
[Raw evidence and source/hardware pins](evidence/panel3-wrap-smoke-v1-2026-10-23/audit.json).

## Cyclic-FDB finite AF_XDP load — 2026-10-23

Existing SRAM candidate468e887c74a4c1ee003b0aab38f38164a7b03ba9df931fe87b063791a789c6ce unchanged.Three physical SFP on dedicatedEKF I210;native probe600a36... unchanged.
Fresh independent source-bank proofs1000each PASS,cycle sanity1000each PASS.
Large-frame cycles10000 and80000each PASS;max240000 unique1514B frames,requested
80000pps/source,host generator overlap999900us (individual1000190/1000096/
1000271us). FPGA EOF80002each,CRC/PHY/revert/FIFOoverflow0;native/ring/NIC tests
and exact test sequence/header/order checksPASS. No calibrated wire-rate or10s
loss-fix claim. Background excess2/source remains unattributed.

Initial missing process library and then wrong RXqueue were preservedFAILs.
Current fixed tuple arrivesRXqueue1 on all3NIC;old receiver default2 yielded0
native frames although NICreceived1000 inqueue1. No RSS settings changed. Private
pinned libxdp/libbpf restore process runtime;optional receiver queue selection,
readiness matching and strict queue-map validation added.Default2/closed800k
queue2 contract preserved.22 offline admission/cycle/single/counter controlsPASS.
Three calibration probes observequeues before new exact proofs. Independent
replay of raw generator/receiver/attached-counter/ACK/static/cleanup dataPASS.
AllXDP IDs0,PCSready7,pktgenabsent,staticNIC/profile bytes unchanged. No FPGA/Si/
I2C/NM/RSS/IRQ/ring/flash modifications. All3leases released. Next bounded10s
queue1 software admission plus fresh native mapping proofs;old10sFAIL unchanged.
[Audit and raw artifacts](evidence/afxdp-wrap-sanity-v1-2026-10-23/audit.json).

2026-10-23 — Selected ingress phase/rejection controls PASS on Dell GHDL4.1.0
(functional RAM). Four independent start-offset pairs ×2/4KiB,8 maximum frames
per source, six broadcasts:192 unicast outputs and96 broadcast copies checked
across eight positive cases, zero observed rejection. Duplicate control detected.
Synthetic controls separately classified1 data-capacity and5 metadata-capacity
rejections with payload/drain recovery. Offline source-start timestamp replayPASS.
This does not classify or fix the physical8frame sustained loss; no HW changes.
See `evidence/ingress-phase-sweep-2026-10-23/README.md` and nested raw reports.

2026-10-23 — Minimum-IFG phase cases PASS on Dell GHDL4.1.0 functional RAM.
Four start-offset pairs×2/4KiB,16 maximum frames/source plus six broadcasts:
384 unique unicast outputs and96 broadcast copies across eight positive cases,
zero rejected commits. Duplicate negative detected; observer data-reject control
PASS. Raw start times prove1538 input clock periods (12-cycle IFG), with no
extra25-cycle pacing. Source snapshots/hashes and independent replay preserved.
These short simulations do not diagnose or fix the physical8-frame loss.
Next prepare cause telemetry, not another unchanged physical load retry.
See `evidence/ingress-burst-phase-2026-10-23/README.md`.

2026-10-23 — Registered FIFO rejection causes: six directed tests PASS on Dell
GHDL4.1.0 functional RAM. New optional trailing output identifies data-only,
metadata-only or both, aligned with legacy overflow; no normal-revert event.
Tests cover all three classes, cycle-wise cause/overflow agreement, exact drain
counts, reset/recovery and existing byte-exact data/metadata capacity fixtures.
Removing only diagnostic additions restores prior FIFO source statements exactly
(source audit, not formal equivalence). V1/V2 raw logs retained; V2 tests final
trailing-port interface. Not wired to core/CSR/UART; whole-switch tests, resource/
timing reports and hardware admission NOT_RUN. See
`evidence/fifo-registered-cause-2026-10-23/README.md`.

2026-10-23 — Optional extended RX diagnostics/KD03 component qualification PASS.
Dell functional-RAM tests:4 real FIFO cause→mailbox→CSR cases and directed3-portW8
switch regression in both legacy5-counter and optional8-counter modes. Migen:
12 poller cases,4 UART cases and both decoders' stream/resync/checksum controls.
Diagnostic top generation PASS; NOT synthesis/implementation/hardware. Count8
actual poller/realCSR mixed-language and combined UART pipeline remain pending.
Old physical8-frame loss unresolved. See
`evidence/extended-rx-telemetry-2026-10-23/README.md`.

2026-10-23 — KD03 mixed pipeline PASS in Vivado2025.2 XSim on Dell: actual
Migen count8 poller/UART with real VHDL three-bank counters, CDC mailbox, CSR
and Wishbone bridge. Three UART packets checked byte-for-byte against VHDL
references: valid, stopped-source timeout/invalid suppression, resumed source.
Host replay checks overflow=sum(cause counters), generations, packet sequence,
checksum and six chunk sizes; six mutated evidence sets rejected. Sources are
synthetic events, not MAC/PHY traffic. Failed environment/testbench attempts
retained. Private GCC-enabled runtime leaves shared image/launchers unchanged.
Stronger changed-prefix partial-publication control queued behind panel build;
no new hardware qualification. See
`evidence/kd03-pipeline-mixed-v4-2026-10-23/README.md`.

2026-10-23 — Strengthened KD03 mixed testV5 PASS: source0/2 counter prefix changes
while source1 clock is stopped. Real poller rejects whole partial batch and UART
marks snapshot invalid; recovery serializes exact reference data/generations.
Host replay PASS; synthetic event source, no MAC/PHY/hardware claim. PanelKD03
syn/route/CDC/DRC offline qualification complete separately; see timing/resource
reports. Physical8-frame loss still unresolved; no new SRAM load performed.

2026-10-23 — KD03 physical SRAM smoke PASS (24 finite frame cases, coherent8RX
counters,allerror/drop deltas0), then closed3stream10s diagnostic FAIL: missing
8/3/3 receiver sequences,14total, exactly matching per-source FIFO data-only
rejects8/3/3. Metadata-only/both/CRC/PHY/revert0;AF_XDP/NICerror/drop0. FinalXDP0,
PCSfresh/link7,pktgenabsent,staticpolicy unchanged;allleasesreleased. KD03 image
35bba31e...7f1389 retained. Original14frame observation is not a repair: data
safety also includes size/sticky guards. V1/V2host-admission failures preserved,
V2mappingproofs/sanityPASS;10s ran onlyV3. Raw UART byte replay, generator/RX/
deadline/static/cleanup audit confirms. See evidence/panel3-reject-smoke-v1-2026-10-23
and evidence/afxdp-kd03-sustained-v3-2026-10-23. No new unchanged load retry selected.

2026-10-23 — First unsafe FIFO decision output PASS14 directed cases on Dell
GHDL4.1.0 functionalRAM. Valid-rejected-commit qualification, data vs size guard,
metadata-only/revert suppression, later credit return, first-state freeze, revert
followed by a different valid rejection, live-event publication alignment, reset
and byte-exact accepted FIFO payload/drain recovery checked. Controlled66free/
67pending and17>16size samples are simulation fixtures,not physical failure
measurements. Snapshot not wired toCSR/UART; no new synthesis/route/hardware.
RetainedKD03 unchanged. See evidence/fifo-first-fault-2026-10-23/README.md.

## 2026-10-23 — optional coherent first-fault metadata export

Dell GHDL V2: 14/14 PASS (real FIFO, eight snapshot phases, causes/revert,
legacy/extended/first-fault whole-switch modes). CSR clock matches cmd.clk and
request-rejection flag is checked. Python/Migen KD02/KD03/KD04 component tests
PASS. Exact scope, logs and inputs: [metadata export evidence](evidence/first-fault-metadata-export-2026-10-23/README.md).
Full mixed KD04 pipeline, synthesis/route and physical tests NOT_RUN. Previous
14 physical data-side rejections remain unresolved; KD03 retained on FPGA.

## 2026-10-23 — KD04 mixed pipeline and passive host capture

The previously pending real VHDL CSR/CDC + generated Migen poller/UART mixed
simulation now PASSes in Vivado2025.2 XSim on Dell: three235-byte packets,
source-clock timeout with changed prefix and partial-publication suppression,
restart/fresh-generation recovery. Raw bytes match independent VHDL references;
six checksum-preserving mutation controls fail closed. Synthetic source events
and metadata; no MAC/PHY or physical throughput claim.

Passive `capture_panel_counters.py` and `wait_panel_ready.py` accept explicit
`--version 4`; default remains2. Strict window validation checks raw/decoded
metadata separately from eight counters and permits local FIFO reset independent
of lifetime counters. Group/single load validators and deployment bundles remain
pending KD04 qualification. No new synthesis/route/timing/HW results. See
[evidence and exact inputs](evidence/kd04-pipeline-mixed-v1-2026-10-23/README.md).

## 2026-10-23 — KD04 load guards offline-qualified

Single/probe/duplex/cycle (including sustained adapter) now accept explicit
`--fpga-version 4`; default2 and explicit3 remain. Capture/readiness use the
requested version. Strict metadata validation stays separate from the eight
monotonic counters; drop conservation checks remain. Local FIFO metadata reset
with lifetime totals retained is accepted. 13 offline suites PASS, including
version propagation, malformed/contradictory evidence and existing bounded
receiver lifecycle controls. One historical synthetic wrapper fixture required
explicit version2 in the test model; initial failure is preserved. Hardware
evidence files are unchanged. [Exact scope and logs](evidence/kd04-load-guards-2026-10-23/README.md).

Deployment dependency bundle and fresh KD04 synthesis/route/CDC/bitstream remain
pending. Software guards do not authorize bypassing build or shared lease gates.

## 2026-10-23 — frozen KD04 host bundle and Vivado job

[Host bundle](evidence/kd04-host-bundle-2026-10-23/README.md):29runtime Python
scripts pinned by SHA; integrity,5negative controls and6isolated entrypoint
help/import checks PASS. Native probe/libs, bitstream, mapping proofs and leases
remain separate. No hardware execution.

[Fresh three-SFP KD04 build](evidence/panel3-switch-firstfault-v1-2026-10-23/README.md)
started on Dell under shared heavy-build lock. Frozen complete source manifest,
generated HDL, generators and dependency lock; source hashes checked before
synthesis. Route follows synthesis; no bitstream emitted. Resource/timing/CDC
qualification is pending. This candidate is3physical ports with CPUdisabled,
not full11 or quad-RISC-V integration. Current hardware remainsKD03.

2026-10-23 KD04 follow-up: exact routed CDC review nowPASS for6reset cones and
18reset/status endpoints, pinned to source digestad69f391...adb80de and actual
route checkpoint; original raw findings retained.36structural rows,positive and
6negative proof controlsPASS. `qualify_panel_candidate.py` returns
PASS_OFFLINE_REPORTS_ONLY with0blockingDRC, internal timing/GrayboundsPASS.
Bitgen launched separately with routeSHA d6898b3a...f5c89e23 and finalDRCgate.
No hardware test or physical-loss fix claimed.

Bitgen follow-up: completed exit0, finalDRC gate passed. Retrieved bitstream
SHA2568ef6027b75c072fe06430d694952330c086ae98faadd39d690643054000d10e6
matches Dell; artifact metadata in bitstream_artifact.json. All Dell jobs done,
shared build lock released. No board programming yet; retained physical KD03
and prior14loss remain unchanged. Next leased SRAM load, coherent KD04 smoke,
then changed diagnostic trial with fallback available and cleanup checks.

## 2026-10-23 — physical KD04 SRAM smoke PASS

Qualified KD04 bit8ef6027b...000d10e6 loaded and retained under all3shared
EKF/DIOT leases, physical JTAG/USB/NIC identity verified.24finiteframe casesPASS;
coherent UARTKD04 final links7, RXEOFdelta11/11/13, all error/reject/dropdelta0,
first-fault words0. Initial settling windowlink0 retained, nextboundedwindow7.
KD03 fallback pinned but unused; normalexit0/allleasesreleased. No SFP/NIC/clock/
flash policy changes. [Raw evidence/audit](evidence/panel3-firstfault-smoke-v1-2026-10-23/README.md).
Prior14physical losses remain unresolved. Next fresh mapping/source proofs and
changed KD04 bounded sustained diagnostic, not unchanged KD03 repetition.

## 2026-10-24 — physical first-unsafe state captured

Fresh KD04 sourceproofs and3stream sanityPASS; closed10s800000x3 trialFAIL,
10missing (4/2/4) match source overflow/data-only deltas. All3first-fault captures
show45free vs46pending64-bitwords,allocation0,headroomguard true; size/sticky false
and metadata ready. Initial/pre-load metadata0. No NIC/nativeerror/drop increments;
CRC/PHY/revert/metadata-only/both0. RXEOF has16unattributed frames.
[Raw evidence/audit](evidence/afxdp-kd04-sustained-v1-2026-10-24/README.md).
CleanXDP/PCS/pktgen/staticpolicy verified,allleasesreleased,KD04retained. No fix
yet. Next offline actualFIFO/arbiter credit/backlog reproduction before selecting
a buffer or credit change. This does not prove faulty credit accounting.

## 2026-10-24 — controlled first-headroom replay

42Dell GHDL casesPASS with actual unchangedFIFO, functionalRAM:2/4KiB x7release
positions x3output phases. Constructed211word backlog leaves45/256words; third
frame reaches46, reproducing physical signature under paused/late output. Earlier
release avoids drop;4KiB passes all constructed cases. Byte-exact payload/drain/
recovery conservation checked. This is not actual switch arbitration or physical
frame trace; root cause on hardware remains open. V1VHDL93testbenchcompile failure
and V2PASS preserved. [Inputs/logs/results](evidence/fifo-headroom-replay-2026-10-24/README.md).
No hardware/production changes. Next actual arbiter/service/credit instrumentation.

## 2026-10-24 — real FIFO/scheduler service model

24model checksPASS with actualFIFO+packet_round_robin,disabledCPUslot,constant
ready sharedsink as production PTPdisabled path.3/4/8active125MHz byteinputs,
W8output,2/4KiB,2traffic patterns,2phases;byte-exact/order/drop conservation.
3active2KiB has0drops in tested patterns.4/8active2KiB hasdrops;4KiBhas0drops
in alltested cases. Maxwait380/570/1330cycles. Some4/8cases capture45/46, but
this does NOT explain physical3port losses. [Evidence and preservedV1/V2failures](evidence/fifo-round-robin-service-2026-10-24/README.md).
Next fullswitch ingress/parser/CRC model withcredit observability. W8/125MHz raw
8Gbps cannot sustain11physical1Gbps sources; fullport variant requires wider/faster
validated datapath. No hardware/buffer change or lossless product claim.

## 2026-10-24 — whole three-port mixed ingress model

8DellGHDL casesPASS (2/4KiB,2spacing patterns,2RXphases), actual unchanged
switch_system/preamble/parser/CRC/FDB/arbiter/output with disabledCPU andKD04CSR.
Per case16testframes/source byte-exact/fullFCS, sourceRX17inclwarmup, CRC/PHY/
overflow0/firstfault0.48generatedfixture CRCresiduals checked. No PHY/linkloss/
drift or corruptCRC negative stimulus in this finite model. It does not reproduce
physical10losses or imply they are fixed. [Inputs and raw logs](evidence/switch-mixed-ingress-2026-10-24/README.md).

Next experimental4KiB ingress candidate is justified by physicalheadroomguard and
controlled42FIFO/24arbiter results; measure fullsubsystem resources/timing/CDC
before deployment. It is a mitigation experiment, not a proven rootcause fix.

## 2026-10-24 — experimental panel ingress4KiB generator

Panel generator now accepts `--ingress-kbytes 4` with switch enabled. Default2KiB
HDL/ROM remains byte-identical;4KiB differs only by explicitIBUF_KBYTES4,2invalid
CLIcontrolsPASS. New label ends `-w8-ib4`, preserving earlier artifacts.
[225input frozen build](evidence/panel3-switch-firstfault-ib4-v1-2026-10-24/README.md)
is running on Dell under sharedbuildlock; no resources/timing signoff yet.
No bitstream/HWchanges. This is a headroom mitigation experiment, not a claim
that physical rootcause is fixed. Existing2KiB image remains the fallback.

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

Bitgen completedexit0/finalDRCgatePASS. Retrieved4KiBbitSHA
36d8f31d4f0787f8966f2477c0ca3178d33dd40d6b4e94ff65d40ece6e39097d
matchesDell;24rowresetexporthashalsoverified. AllDelljobsdone/sharedbuildlock
released. NoHW;actual2KiBKD04unchanged. Nextall3leases/identity+finiteSRAMsmoke
with2KiBfallback,thenfreshsourceproofsandbounded4KiBload ifsmoke passes.

## 2026-10-24 — physical4KiB mitigation smoke and boundedloadPASS

Qualified4KiBbit36d8f31d...6e39097d loaded/retained;24finiteframecasesPASS,
then separate leased3freshsourceproofs+sanityPASS. Closed10s3x8000001514B
80000pps trialPASS:2400000unique,0missing/duplicate/reorder; allFPGAreject/
error deltas0,firstfault0, native/NICerrors0.12extraingressEOF and2foreignRX
separately unattributed. RawUART/proofs/generator/deadline/static/cleanup replay
PASS. FinalXDP0/PCSfresh7/pktgenabsent,leasesreleased. No NIC/SFP/clock/flash
changes. [Smoke](evidence/panel3-firstfault-ib4-smoke-v1-2026-10-24/README.md),
[load and exact scope](evidence/afxdp-kd04-ib4-sustained-v1-2026-10-24/README.md).

Prior2KiB10missing failure stays intact; one4KiBsuccess is observedmitigation,not
physicalrootcause/all-load/full11/CPU acceptance. Next bounded repetitions and
other frame sizes/asymmetric loads under existing sharedgates.

## 2026-10-24 — repeated4KiB/size hardware matrixPASS

3freshsourceproofs+sanity,2closed10s1514B trials(3x800000each),finite60B/512B
trials(3x80000each)allPASS. Matrix5280000unique/0missing/dup/reorder; FPGA/NIC/
nativeerrors0,overflow0,firstfault0. Withprior4KiBtrial:7680000taggedframes and
3separate10srunswithoutloss,notonecontinuoussoak. All3leasesreleased,4KiBretained.
[Rawrecords and independentreplay/6negativecontrols](evidence/afxdp-kd04-ib4-matrix-v1-2026-10-24/README.md).
80kppssmallframes notfull1Gbps;loadchecker verifiesheadersequences,notfullpayload.
Asymmetry/full11/CPU remainsunqualified. Offlinegap:currentHDLfixture88B5 differs
fromphysicalpktgenIPv4/UDP;addmatchingfixtures next. Native2sources/1destination
requiresnew per-source contract,notweaker wrong_source checks.

## 2026-10-24 — pktgen IPv4/UDP simulation and two-source scoring

8whole3switchGHDLcasesPASS at2/4KiB,2spacings/2RXphases,nowIPv4/UDP/NICMAC
geometry matching physicalpktgen tuple,60/512/1514B bodies.48IPchecksum/FCS
fixtures checked,byte-exactegress/17RXinclwarmup/source,CRC/PHY/overflow0.
Syntheticpayload,notcapturedphysicaltrace;doesnotexplainoldrare2KiBfailure.

Separate2sourcehostclassifier unitPASS optimized+ASan/UBSan,per-sourcebitmaps,
unknownforegroundstillwrong_source;integrity/missing/progress/completeness distinct.
No nativeexecute/CLI enabled andoldnative unchanged. [Inputs/logs/scope](evidence/pktgen-ingress-and-multi-source-2026-10-24/README.md).
Next separatelyboundednativeintegration+cleanup/deadline controls beforeasymmetricHW.
NoHWchanges;prior4KiB7.68Mframeevidenceunchanged.

## 2026-10-24 — separate boundedtwo-source native candidate

Candidate afxdp_rx_two_source compiledoffline;only2otherNICMACs/100+100frames/
1514B/queue1or2/20s/privateACK admitted,old--execute disabled. Separateper-source
sequences+missing,unknownforegroundstrict,allprogress required. Successfulnative
statusOBSERVED_TWO_SOURCE_RX is NOTcongestionPASS. SharedUMEM/ownedIDdetach
controls source-identical tooldreceiver. Inheritedselftest,5CLIrejections and
3unitprograms optimized+ASan/UBSanPASS. [Exact inputs/logs/remaininggates](evidence/afxdp-two-source-native-offline-2026-10-24/README.md).
No deploy/NIC/HW/FPGAchanges;oldnativepin retained. Dedicatedhostcontroller/
generator/counterconservation+negativecontrols required beforeasymmetricHW.

## 2026-10-24 — fan-in softwaregate offline

7offline suites+closedgeneratordryrun/sharedCPUrejectionPASS. Purecontrollergate
requires2sourceproofs/sameRXqueue,coherentRX+TXsnapshots,3sgenerator+drain,
finalattachedcaptureandoneownedACK;strictcounter/sequence/backgroundbounds.
Examples are synthetic,notHW. [Inputs/scope/gap](evidence/afxdp-fanin-controller-offline-2026-10-24/README.md).

Important: legacy8bitTXerrorcounters are snapshot-consumed/saturating,notlifetime.
CurrentKD04UARTexportsRXonly;newpreflightcorrectlyrejectsactualmissingTXcapability.
Nextoptionalcoreclock64bitTXoverflowexport+coherent/versionedCSR/telemetrytests
andfreshbuildgates,thenliveexecutor. NoNIC/FPGA/HWchangeornewHWacceptance.

2026-10-24: optional TX_OVERFLOW_DIAGNOSTICS device-6 lifetime bank: Dell GHDL elaboration PASS; existing directed forwarding suite PASS with bank false and true (completion 153973 ns each). No intentional-overflow/CSR conservation proof, UART export, new timing/resource measurement or hardware run yet. Evidence: evidence/tx-overflow-csr-offline-2026-10-24.

2026-10-24 TX diagnostics offline conservation: Dell GHDL synthetic four-channel
event/CDC/device-6 CSR PASS (4506 ns), including 300 events, held/non-consuming
reads and reset. Real fifo_priority/adapted fifo_packet -> lifetime bank -> CSR
PASS (20486 ns): offered13=accepted5+overflow8, exact packet bytes, drain and
recovery; counter remains8 after reads/drain. First testbench VHDL93 analysis
failure retained. Component-level proof; whole-switch device6 overflow wiring,
UART export, implementation and hardware qualification remain pending.
Evidence: evidence/tx-overflow-conservation-2026-10-24.

2026-10-24 whole-switch TX overflow integration PASS on Dell GHDL. Two physical
ports + CPU, learning, W16/125MHz modeled clocks, stopped output1; twelve
1518-byte CRC-valid frames offered after FDB warmup: two byte-exact accepted,
ten TX FIFO overflows. Device6 reports10 on output1 and0 on source/CPU. Device4
input0 reports13 checked EOF including warmup and zero ingress overflow.
Repeated snapshot after drain retains10; recovery frame passes byte-exact.
Completion290429ns. This verifies switch_system wiring through actual learning,
forwarding and output queue to CSR; no GTP/PCS/hardware or throughput signoff.
Evidence: evidence/tx-overflow-whole-switch-2026-10-24. UART export and fresh
implementation/CDC/timing remain pending before physical fan-in tests.

2026-10-24 isolated panel TX Wishbone poller: nine Migen synthetic bus cases PASS, CPU-less counter count rejected; existing RX poller18 cases PASS. Fresh/final generation and exact schema/count checks, no partial publication. Not connected to UART/top or real VHDL CSR yet. Evidence: evidence/tx-overflow-poller-offline-2026-10-24.

2026-10-24 actual Migen TX poller + VHDL Wishbone/CSR/mailbox XSim PASS at14586ns on Dell. >255 events conserved, stopped-source timeout retains previous successful publication with valid0, fresh acquisition recovers. Initial attempt failed for missing GCC, preserved; separate runtime image fixed tooling without changing shared runtime. UART/top integration and new implementation remain pending. Evidence: evidence/tx-poller-mixed-2026-10-24.

2026-10-24 combined RX/TX poller behavioral6-acquisition sequence PASS with exclusive bus, failure retention and recovery. Separate KD05/271B UART + decoder PASS at divisors4/7; existing RX18/UART6 cases PASS. Components not connected to each other/top yet; no combined mixed-HDL or hardware result. Evidence: evidence/rx-tx-poller-offline-2026-10-24.

2026-10-24 connected actual RX/TX Migen collector -> KD05 UART bitstream -> strict decoder: six complete behavioral packets PASS (success/errors/recovery), busy UART start pulses ignored with no extra acquisition; stream7chunk sizes/noise/CRC-XOR corruption resync/flag controls/64bitCPU PASS. Initial malformed synthetic first-fault fixture rejected, corrected and failure retained. Real VHDL CSR combined pipeline and top remain pending. Evidence: evidence/rx-tx-pipeline-offline-2026-10-24.

2026-10-24 full mixed pipeline PASS: real VHDL RX/TX event banks/CSR/Wishbone -> actual generated Migen combined collector/UART -> host decoder of813 sampled UART bytes. Three packets success/TX stopped-clock timeout/recovery; exact source event conservation, invalid-data suppression and fresh generations PASS. Synthetic events, not Ethernet/GTP/PCS/hardware. Evidence: evidence/rx-tx-pipeline-mixed-2026-10-24. Production top/provider and new implementation remain pending.

2026-10-24 panel KD05 opt-in top generation PASS; legacy KD04 Verilog and ROMs byte-identical to qualified4KiB snapshot; four missing-prerequisite CLI rejections PASS. Separate frozen Dell Vivado synth/route job launched, results PENDING. No bitstream or hardware action. Evidence: evidence/panel3-switch-rxtx-ib4-v1-2026-10-24 and evidence/panel-rxtx-generation-2026-10-24.

2026-10-24 KD05 raw-packet fan-in provider pure tests PASS: normalized validated RX/TX; sequence/generation wrap, CPU/link/fault/invalid/version/type rejection and stale/gap/counter-reset checks. No I/O/capture or live fan-in executor yet. Hardware unchanged. Evidence: evidence/kd05-fanin-provider-offline-2026-10-24.

2026-10-24 KD05 candidate exact CDC positive+8mutation controls PASS: manifest/ASYNC_REG/INIT/fanout/chain/unreviewedsource/TXclock/TXcount. Read-only Vivado audit of routed checkpoint. No bitstream/hardware action. Evidence panel3-switch-rxtx-ib4-v1-2026-10-24/cdc-audit-v2.

2026-10-24 KD05 bitstream generated successfully on Dell from exact reviewed route hash; final DRC no blocking errors, remote/local bitstream/finalDCP/DRC SHA256 matches. NOT_LOADED. Passive capture/readiness --version5 added (default2 unchanged), window10negative mutations and legacy KD02/03/04 regressions PASS; no UART/HW access. Evidence panel3-switch-rxtx-ib4-v1-2026-10-24 and kd05-capture-offline-2026-10-24.

2026-10-24 physical KD05 SRAM three-SFP smoke PASS24finite cases; raw UART replay PASS, linkmask7 after settling, RX EOF13/11/11 with all error/reject counters0/firstfault0; physical+CPU TX overflow0 and fresh generation. Final noXDP/noPktgen/NICsUP, leases released. KD05 SHA7d7ce9ec7752f02e1449c06674f5984fd9f1de37fb9989edf5fdb1b4822d9e4e retained. No flash/OTP/SFP/NIC reconfiguration. Not sustained/fan-in qualification. Evidence: evidence/panel3-kd05-smoke-v1-2026-10-24.

2026-10-24 backend-driven fan-in orchestration13synthetic cases PASS plus barrier/rawKD05provider regressions. Tests enforce callback order, final snapshot before privateACK, cancellation after partial owned launch and unknown-cleanup lease retention. No live backend or hardware test; raw queue/native identity/actual process lifetimes remain to implement/qualify. Evidence: evidence/fanin-executor-offline-2026-10-24.

2026-10-24 native two-source transcript18synthetic cases PASS; privateACK real-child process4cases PASS (success/EOF/hang/trailing), existing executor13cases PASS. Process exit explicitly does not certify XDP cleanup. No native deployment/BPF/NIC/HW; live backend remains incomplete. Evidence: evidence/two-source-transcript-offline-2026-10-24.

2026-10-24 concrete fan-in backend implemented; offline patched-I/O controls PASS closed commands/source identities/XDP id+mode+interface/foreign no-detach/nonroot/KD04 rejection. Executor13 and real-child4 regressions PASS. Full backend/process integration, KD05 fresh source-proof tooling and outer leased harness pending; native candidate not deployed, no new HW traffic. Evidence: evidence/fanin-live-backend-offline-2026-10-24.

2026-10-24 explicit KD05 single-source proof/stable snapshot support PASS synthetic delta and errors; replay10synthetic proof cases PASS; legacy stable/trial/background regressions PASS. Complete live backend+realchild/privatepipe3cases PASS with privileged I/O and proofs mocked (success/finalcapture failure/foreignXDP unchanged). No physical source proofs or native candidate deployment. Evidence: evidence/kd05-source-proof-offline-2026-10-24.

2026-10-24 physical fan-in v1: two fresh1000frame sources -> same I210 destination, queue1 each, proof/static/cleanup PASS. Two-source control FAIL before generator: coherent KD05 baseline masks6 vs preflight7 after native attach; cause unproven. No fan-in generated or overload attempted. Cancel/final XDP0 allNICs/pktgenabsent/PCS7, rootexit1/leases released. RawFAIL retained/replayed. Offline baseline-only link-settling fix5controls+pipe/proof/fullbackend process regressionsPASS, not retriedHW. Evidence: fanin-kd05-hardware-v1-2026-10-24 and fanin-kd05-baseline-settling-offline-2026-10-24.

2026-10-24 physical fan-in v2: fresh2source1000proofs queue1 PASS; bounded link settling3windows succeeds. Historical40k/source control received198/200, missing2 matches destinationTXdelta2; no dup/reorder/CRC/PHY/ingress/native-kernel errors. RootFAIL NICcounterepoch reset sampled across attach/detach; independently lossy control still FAIL. No overload. FinalXDP0/pktgenabsent/PCS7,leasesreleased. Offline NIC sampling moved inside attached snapshots; separately named20k control added, old40k unchanged; ordering/fullbackend/settling/profile tests PASS. Evidence: fanin-kd05-hardware-v2-2026-10-24 and fanin-v2-corrections-offline-2026-10-24.

2026-10-24 physical fan-in v3: fresh queue1 proofs PASS;20k/source control199/200,missing1 matches destinationTXdelta1, ingress100+100+2background; no CRC/PHY/ingress/native errors. Attached NIC deltas valid/errorfree. RootFAIL on immediate post-detach carrier/operstate change; independent leased full policy/XDP/pktgen recovery capture PASS. Allleasesreleased;overloadnotattempted. Host average timing is not wire pacing. No further lower-rate retry. Offline post-detach readiness-before-exact-policy4controls/fullbackend3casesPASS. Evidence: fanin-kd05-hardware-v3-2026-10-24 and fanin-v3-post-policy-offline-2026-10-24.

2026-10-24 controlled whole-switch fan-in pacing/burst model prepared (100MTUframes/source, golden300IP/FCS fixtures). First sequential case timed out240s/rc124, no functional result. New four-case900s parallel job RUNNING on Dell; ideal20k/40k and fabricated line-rate bursts, byte/order/CRC/RX+TX conservation assertions. Not actual wire trace/PHY/link-reset model or hardware retry. Evidence: evidence/fanin-pacing-simulation-2026-10-24.

2026-10-24 controlled whole-switch simulation4cases PASS: ideal20k twoRXphases and40k accept200/200/drop0; fabricated two-line-rate burst accepts101/drop99, ingress/CRC/PHY0, exact bytes/FCS/order and lifetime accounting. Not physical burst proof. Added optional low TX queue rejection/first-state exports through adapters/core; four realFIFO input1/8B metadata/data pressure tests PASS (13=5+8 and13=3+10), first-state freeze/recovery. Not yet CSR/UART or new implementation/HW. Evidence: fanin-pacing-simulation-2026-10-24, dell-switch-fanin-pacing-v2-2026-10-24 and tx-low-fault-export-offline-2026-10-24.

2026-10-24 extended TX CSR/20word poller/KD06 components PASS: real whole-switch W8 stopped-egress12=2+10dataonly and validfirststate/drain/recovery; legacy whole bank PASS, poller18cases,6packet Migen pipeline, UARTdiv4/7 and strictstream controls PASS. Full VHDLCSR20->Migen->KD06UART sampled1197B/3packets XSim PASS success/timeout/recovery, synthetic source events/metadata. Initial TB UARTdeadline failure and wrong-version fixture failure retained. No panel top/new route/HW yet. Evidence: tx-reject-csr-offline-2026-10-24 and kd06-pipeline-mixed-2026-10-24.

2026-10-24 KD07 physical3SFP finite smoke PASS24bytecheckedcases and rawUART
replay. RX/TXerrors/drop0,3linksUP,monitor short blocked episodes8/9/10cycles
(onecycle each,maxabsolute1 before/after); no linkdown/restartdelta. Runtime
SHA dc7258d8...c9af32a retained, leases released. Not sustained/fanin/full11/CPU
qualification. Evidence panel3-kd07-smoke-v1-2026-10-24.

2026-10-24 KD07 physical finite fan-in PASS: control200/200/drop0; overload
105unique+95missing,TXdata-only95,metadata0; RX/NIC/nativeerrors0,link/restart
events0. Destination acceptedbytecycles200*1526/105*1526exact,overloadblocked0
(globalmax1unchanged). Firstfaultfree108/pending109. Generic accounting bounded
by2/5background ingress. Leasesreleased/runtime7retained. Two shorttrials only;
previous intermittent control loss not declared fixed. Evidence fanin-kd07-hardware-v1-2026-10-24.

2026-10-24 KD07 repeatability:3predeclared20kcontrols PASS600/600total,TXdrop0,
accepted305200bytes each,maxblocked1cycle,blocked55/96/102cycles,errors0.
Linkdown/restart increments0 INSIDEeachinterval; histories13->15->17between
trials show outside-windowevents,not continuouslinkstability. OldTXdrop95
retained/firstfaultclearedlocalepoch. Evidence fanin-kd07-repeat-v1-2026-10-24.
NoFPGAwrites/leasesreleased,notrare-loss/sustainedproof.

2026-10-24 KD07 max-80k enp23->21 physical PASS80000/80000unique,noFPGA/NIC/
nativeerrors/drop;accepted122080000bytecyclesexact;maxblocked1/no link-reset
incrementsinsideinterval. Pktgenreported1000270us/79978pps,requested80kpps/
nominalwire984.32Mbps;notcalibratedwirepacing/sustainedproof. Sharedleases
released,SRAMunchanged. Evidence kd07-max80k-v1-2026-10-24;root.scopeoldfanin
textiserratum,actualcommand/audit80000MTUone-source.

2026-10-24 KD07 max-80k second source enp25->21 PASS80000/80000, native/NIC/FPGA errors/drop0; RX[1,80000,0], accepted122080000 exact, blocked11920 single-cycle episodes/maxABS1, no link/restart/inactive increments inside interval. Fresh1000proofqueue1PASS/raw replay/static cleanupPASS/leasesreleased/noFPGAwrites. Evidence kd07-max80k-source25-v1-2026-10-24. Separate finite nominal1s direction, not sustained or wire-pacing proof.

2026-10-24 KD07 group snapshot offline:20group tests PASS including real raw
KD07 replay,6mutation classes and mocked attached3NIC acquisition; existing
sustained regressions PASS. Initial self-window generation failure retained and
corrected using strict KD07 raw/provider window validation. Live cycle/LiveOps/
proof admission remains legacy-only; no sustained hardware trial or HW access.
Evidence kd07-group-snapshot-offline-2026-10-24. Next complete explicit7 cycle
proof/diagnostic/cleanup integration before leased10s three-stream test.

2026-10-24 KD07 explicit cycle adapter offline PASS:10cycle/20group/6sustained
plus KD07 source-proof regressions. All3 directional fresh proofs+queue match,
strict native pin, rawUART telemetry and diagnostic save beforeACK/cross-window
rejection. Mock gate rejection confirms noACK+cleanup; actual KD07 single-stream
raw diagnostic replayPASS. Initial mock fixture failure retained. NoHW/FPGAwrites.
Evidence kd07-cycle-adapter-offline-2026-10-24. Next leased frozen3proof/cycle
sanity, onlyifPASS existing max-80k-10s; no concurrent HW result claimed.

2026-10-24 KD07 physical cycle10s PASS2400000/2400000 (3x800000MTU at requested80kpps), after fresh3proofs and3x1000sanity. No native/NIC/FPGA errors/drop; RX[800006,800005,800005] includes16background, nativeforeign1/1/0. TXblocked65454/30382/48457singlecycles,maxABS1; no link/restart/inactive increments insideepoch. Hostoverlap10000089us, not calibratedwirepacing. RawUART/native/NIC/static/generatorreplayPASS/leasesreleased/noFPGAwrites. Evidence kd07-cycle-sustained-v1-2026-10-24. One bounded MTU cycle, not allsizes/full11/CPU/historicallossfix.

2026-10-24 KD07 physical min/mid cycle PASS240000/240000 each (480000total), three concurrent sources80kpps/nominal1s, frame60/512BwithoutFCS. No native/NIC/FPGA errors/drop/link-reset increments insideepochs. RXbackground10/12 unattributed; blockedall singlecycles/maxABS1. Requestedwire53.76/343.04Mbps perlink, NOT smallframeGbEline-rate proof. Fresh3proofs/sanityPASS/rawreplay/staticcleanupPASS/leasesreleased/noFPGAwrites. Evidence kd07-cycle-small-v1-2026-10-24. Next asymmetric congestion/recovery.

2026-10-24 recovery sequence v1 STOP before overload: fresh2proofsPASS/control
200/200/drop0/errors0/background7,accepted305743 includes543unattributed bytes.
Root invalid profile name rejected before overload backend/traffic; no recovery
result. CleanupPASS/rootexit1/leasesreleased/noFPGAwrites. Evidence
kd07-fanin-recovery-v1-2026-10-24. Corrected frozenv2 prevalidates allnames before
HW; closed20k/80k/20k tuplesPASS offline, hardwareNOTRUN. Not HWfault/PASS.

2026-10-24 KD07 congestion/recovery v2 FAIL recovery: before200/200drop0; overload105/200+95TXdataonly rejects; after199/200+1TXdataonly reject, background29>16 (not exact per-test attribution). Recovery firstfaultfree134/pending135/headroom1/metaready1. No RX/native/NIC errors, no link/restart/inactive insideintervals/maxblockedABS1. RawreplayPASS preserves failinggrade/rootexit1clean/leasesreleased/noFPGAwrites. Evidence kd07-fanin-recovery-v2-2026-10-24. No unchangedretry/boundrelaxation; nextoffline arrival/background instrumentation and causal review.

2026-10-24 recovery causal review OFFLINE: actual destinationlink/restart ABS
51->53->55 between trials (insideincrements0), so no uninterrupted recovery
proof. RXbackground2/13/29 and credit134/135 remain observations, rootcause
unresolved. Added optin bounded host-outgoing non-test metadata eventlog cap4096,
defaultoff, overflowinvalidatescoverage/no payload/no wire timing claim.
5background/event+9background regressionsPASS/noHW. Evidence
kd07-recovery-causal-review-offline-2026-10-24. Nextobserver lifecycle+overlap/
coverage/cleanup tests before changed physicaltrial; bound16 unchanged.

2026-10-24 observer lifecycle offline prototype: explicitKD07 ObservedLiveBackend,
READYbeforeRX,30s boundedcapture, postRXcleanup intervalreview and finally owned
observercancel.12background testsPASS incl actual localchild timeout/reaping and
interval failures; KD07 regressions exit0. NoHW. Evidence
kd07-observer-lifecycle-offline-2026-10-24. Full fake-process adapter path still
required before HW admission; old recoveryFAIL/bound16 unchanged.

2026-10-24 observed adapter methodpath offlinePASS:15background tests incl fake
observer READY/order/fullbaseline-finalinterval/coveragefailure/deadprocess/cancel,
plus actual localchild lifecycletests. NoHW. Frozen kd07-observed-recovery-v1-
2026-10-24 preparedNOTRUN; samecontrol/overload/control limits/background16,
newpassivemetadata30s. Doesnotproveuninterruptedrecovery/wiretiming.

2026-10-24 observedcontrol FAIL199/200 beforeoverload, RX[2,100,100]/TXdataonly1,firstfault166/167headroom,accepted199*1526exact,maxblocked1/no link-resetinsideepoch. Observer30s socket/eventcoveragePASS,10outgoingbackground allNIC21,none23/25; AF_PACKETnotcompleteTX/wirevisibility/pacing. Overload/recoveryNOTRUN. RawreplayFAIL preserved/cleanupPASS/leasesreleased/noFPGAwrites. Evidence kd07-observed-recovery-v1-2026-10-24. Background29notnecessary forloss;rootcauseunresolved/observereffectunknown. NextofflineboundedFPGAarrival/creditcapturedesign+sim beforechangedimage.

2026-10-24 proposedKD08trace DESIGNONLY/input-domain signal+credit audit and
separateoutputdomain/CDCrequirements documented. Offline ring reference4tests
PASS freeze/wrap/revert/provisionalstate/sameedgecredits; NOTRTL/eventmask/CDC/
resource/timingproof. NoHW/FPGAchange. Evidence kd08-trace-design-offline-2026-10-24.
NextstandalonerecorderRTL+coincidentmask testsDell thenrealFIFOcausalbench.

2026-10-24 standalone fifo_event_trace RTL DellGHDL93PASS marker266ns/watchdog5us,
DEPTH8wrap/readtimestamp/triggerincluded/coincidentmask/firstunsafe+revert/reset/
frozenimmutable/unusedzero. InitialTBstd.envcompilefail corrected to93. No actual
FIFOintegration/CSR/CDC/synth/HWproof. Evidence fifo-event-trace-rtl-offline-
2026-10-24. NextdefaultoffrealFIFOqualifiedevent taps+controlledheadroom tests.

2026-10-24 realfifo optionalEVENT_TRACE defaultOFF: DellGHDL4cases ON/OFF x
controlledSTALL/pacedPASS exactpayload/checkcounts4+1/5+0, trace134/135 andlast
rejectrowordinal3/frozen. Legacydefaultoffprioritybench2casesPASS. InitialVHDL93
portactual/stalecache failures retained/corrected. No166/167/asynceventscoreboard/
CSR/synth/HWclaim. Evidence fifo-trace-real-offline-2026-10-24; next those cases
before panelpropagation. KD07unchanged/noboardleases.

2026-10-25 FIFOtrace Dell8casesPASS incl8nsinput/10nsoutput, synthetic166/167
byextra256Bdrain,134/135baseline, ON/OFF payloads4+1/5+0. Directedfrozenrow
scoreboard4starts3commits1reject1unsafe/ordinal/timestamp/reserved/credit6or7PASS.
Initialfixturebytes-vs-wordsFAIL retained/corrected. NoRTLchanges/HW/CDCsignoff.
Evidence fifo-trace-async-scoreboard-2026-10-25. Nextintegratedreset/revert/scope
qualification beforeCSR/newimage; notphysicalrootcauseproof.

2026-10-25 realFIFO trace reset/revert8casesPASS DellGHDL:ON/OFF x8/8or8/10ns
xunsafe134/135revert orresetqueued+partial. Provisionalunsafeverifiedbefore
revert/nooverflow/noeventfreeze; exact4received+1reverted; resetnoframeleak/
fresh99exact. NotMACCRC/stoppedclock/CSRproof. NoRTL/HWchanges, evidence
fifo-trace-reset-revert-2026-10-25. Nextscopeconstraints+coherentrowread review
before upperinterfacepropagation/synth.

2026-10-25 trace scope/localread epochPASS Dell: ordinalwrapexpires/invaliddata/
reset/newcapture/localreadlatency controls,346ns. 8realFIFO+8resetrevert regressions
PASS;4expectedinvalidscope cases assertpropermessage(input4/buffer2/desc8/
precommit). Scopeguardsnotprovensynthesized. NoCSR/CDC/HW/resourcesignoff.
Evidence fifo-trace-scope-read-2026-10-25. Nextcoherentlocalrowresponse/epoch
strategy beforemailbox+upperCSRpropagation. KD07same/noboardleases.

2026-10-25 localtrace rowreader DellPASS standalone176ns+realrecorderconnected69ns,
requestlatched/twoclocksyncread/coherentheader/busyreject/metadatachange/reset/
expiry/invalidindex/wrappedrow. NoCSR/CDC/persistentepochproof;generationresets
locallyandmaywrap, notbulkepoch. NoHW/boardleases. Evidence fifo-trace-row-reader-
2026-10-25. Nextsourcewrapper epoch/reset-invalidation design/tests beforeCSR.

2026-10-25 managementtrace sessionguard DellPASS169ns andactualsnapshotcombined
606ns. Localresetstickyinvalid evenclockstopped;64tokenretained/resetonlyglobal,
explicitnewsessions; sourceclockstopnoACK/busypersists/resetabort/recoverytoken3
withmailboxgeneration1. Notphysicalpulse/CDC/resourceproof orproductiontimeout/
rowprotocol. Evidence fifo-trace-session-guard-2026-10-25. Nextbidirectional
index/token/localrowresponseecho+boundedtimeout tests. NoHW/leases/KD07same.

2026-10-25 bidirectionaltrace transport DellRTL PASS2876ns (src14/dst10ns),
actualcdc_snapshot104/448b+localrowreader/mockRAM; requestindex/tokenecho,busy
reject,stoppedsource64cycletimeout/lateoldreplyignored/newread,sourceerror,
sessionchange/resetmidflight/recovery. NoactualFIFO+guardcombined/CSR/physical
CDC/resourceproof. Evidence fifo-trace-transport-2026-10-25. Nextcombinedguard/
recorder tests thenregisterbank/hostbulkreplay beforefullimplementation/newimage.

2026-10-25 combinedactualFIFOtrace+sessionguard+twoCDCmailboxes+localreader PASS2
cases (input8ns/management10ns/output8or10ns). Bulkrowsdecoded134/135+rejectordinal3,
resetpendinginvalidatesoldsession/newFIFOcapturenewtoken/final3exactframesdrain.
107.106us/watchdog180us. Initialreservedlabelcompilefailure retained/fixed.
NoHW/CSR/hostbulk/synthproof. Evidence fifo-trace-combined-2026-10-25. NextCSR
registerbank+stricthostbulkreset/stale tests beforeupperports/newimplementation.

2026-10-25 traceConfigBusbank RTL716nsPASS actualguard/transport/mockRAM with
schema/token/index/data/busywrite/invalidindex/sticky/reserved/foreign controls.
Strict14wordhostdecode4testsPASSinclwrapped64row/missingduplicate/session/error.
TwoactualFIFOcombinedRTLbinarycaptures15rows each decodedPASS, keptseparate
acrossglobalreset. NotactualFIFOthroughCSR/Wishbone/physicalproof. Evidence
fifo-trace-csr-host-2026-10-25. Nextoptionalportpropagation/combinedWBactualFIFO.
NoHW/leases/KD07same.

2026-10-25 optionaltrace propagatedfifo_priority/switch_port_tx/core(defaultOFF,
selectedcoreport). Priorityactualreset+CDC/host2casesPASS15rows each,direct8cases+
4scopenegativesPASS. Initialterminalprecommitassertoverstrictfixed(nodatapath
change),failurekept. Whole-switchW8 traceOFF TXprogressWishboneregressionPASS
292.893us. Enabledcorepathnotyetfunctionallytested. Evidence fifo-trace-port-
propagation-2026-10-25. Nextswitch_system DEV8ackslot+selectedtraceWBtest/noHW.

2026-10-25 selectedtrace whole-switch W8/P2CPU functionalRAM WishbonePASS308.365us:
12MTUoffer=2accept+10reject/byteconservation/drainrecovery, device8port1base32 all
11trace rows readactualWishbone->strict hostbulkdecodePASS. UnselectedwindowWB
error/noalias;globalreset clearsvalid/token/payload viaWB. Evidence switch-trace-
wishbone-2026-10-25. NoHW/GTP/synth/physicalCDCproof;nextpaneloptin/poller/source
freeze/newimplementation+exactCDCbeforeimage. KD07same/noboardleases/jobsDONE.

2026-10-25 standalonePanelTraceRowPoller45syntheticscenariosPASS (14modesx3ports+
3atomicfailedsecondreadcases) andVerilogelaborationPASS, scopedDEV8/token/index/
freshtid/oldpayloadvalid0/timeout checks. NoactualmixedCSR/UART/top/HW. Evidence
panel-trace-row-poller-offline-2026-10-25. ExistingKD07generatorunchanged;next
buscollector/versionedtraceUART/mixedsimulation beforecompleteoptin/newbuild.

2026-10-25 KD08components offlinePASS:8rowatomicburst5syntheticcases(8+3history,
bus/session/metadatafailure,64boundary60->4/next0), UART1059B sampledactualbits
atdiv4/7->strictdecode2packets/atomicbusy/errors/independentvalid/reserved/session/
streamchunkcontrols. Initialinvalidflagtestexpectation corrected/preserved.
NoactualmixedCSR/pipeline/top/HW. Evidence panel-trace-chunks-uart-2026-10-25.
Nextsharedbuscollector/combinedpipeline tests thenactualVHDLmixed beforetopoptin.

2026-10-25 connectedKD08pipeline5packetMigen syntheticCSR simulationPASS sharedbus
exclusion/8+3/tracebuserror/RXcountererror/independentvalid/indexreset/recovery/
busyrefusal/UARTsampleddecode. Optin--trace-port0/1/2generationPASS and3invalid
CLIcases; frozenKD07VerilogROM+existingKD06identityPASS. NoactualVHDLmixed/
implementation/HW. Evidence panel-kd08-connected-generation-2026-10-25.
NextactualmixedCSR/Migen/UARTsuccess/reset/stoppedsourcebeforefrozenDellVivadojob.

2026-10-25 actualVHDLCSR/trace recorder->generatedMigenKD08pipeline->sampledUART
mixedPASS5295B/5packets,8+3/session1,sourceclockstop/error5,countersvalid,
tracereset/session2,new8,progress1stop/countererror2source4+validtrace3. Strict
host7Bchunkreplay/sourcehash/marker/noassert checksPASS. Synthetictraceevents,
notfabrictraffic;notresourceproof. v1missing7seriespackagebodyelaborationFAIL
preserved,v2PASS/2.235356ms/3mswatchdog/DellXSim2025.2. Evidence kd08-mixed-
2026-10-25. NoHW/jobsremain;nextfrozenpanelbuild/fullroute/newexactCDCbeforeHW.

2026-10-25 KD08 hardware smoke FAILED BEFORE TRAFFIC: KD07pre-readyPASS, candidate30sprogrammingtimeout (too shortfor1MHzbittransfer),rollback30stimeout,guarded90sKD07recoveryMPSSEstall/exit124. FinalUARTempty,FPGA runtimeUNKNOWN. USBenumerates/NICsUPdo notestablishhealth. No testprocess/XDP/pktgen remains; leasesreleased. PhysicalKasliUSBreconnect required beforefurtherHW. Evidence panel3-kd08-smoke-v1-2026-10-25/HARDWARE_FAILURE.md.

2026-10-25 priorFTDI/MPSSEblockRESOLVED byuser-authorizedtargetedUSBDEVFS_RESETusb1-1(.243s); actualPCIcontrollerIntel00:14.0,eightTIcontrollersalsoobserved. JTAGPASS,verifiedKD07SRAMrestore90sboundPASS,twofreshbyte-replayedUARTwindowsmask7+24framecasesPASS. CleanNIC/processpostcheck/leasesreleased;KD07retained. NoVBUSpoweroff/PCIereset/otherUSBreset orKD08proof. Evidence diot-usb-recovery-2026-10-25.

2026-10-25 KD08correct-timeoutv2physicalsmokePASS:verifiedKD07baseline/JTAG,program112sboundPASS,24framecaseszeroerrors,rawUART8replayPASS,allcountererror/reject/overflowdeltas0/TXlinkrestartinactive0;3NICUP/noXDP/pktgen/process/leasesreleased.KD08retained6dab60b9...1d273e.Startupfirstwindownotready/secondPASSretained.Tracehistoryunfrozen/error5/count0EXPECTED,nophysicalhistoryproof/no20klossfix/full11/SoCproof.Evidence panel3-kd08-smoke-v2-2026-10-25/audit.json.

2026-10-25 KD08 firstrejecthardwarePASS:2x100overload,104unique/96missing/96data-onlyTXdrops,background8within16;bothsourceproofsPASSqueue1,allattachedTXlinkrestartinactive0. Complete24row/session6UARTtrace/141artifacthashesreplayedPASS:unsafe134free/135pending;credit32wordsthencommit166free/190pending55cycleslater. Independentfirstfaultmetadataagrees. CleanupXDP0/pktgenabsent/PCSready/nochild/leasesreleased,KD08retained. Not20kcontrolrootcause orwire-rateproof. Evidence kd08-first-reject-v1-2026-10-25/audit.json.

2026-10-25 KD0820kcontrolv1INCOMPLETE:2sourceproofsPASS,3baselinewindows→9.638sremainingaftergenerator<12shistoryreserve,abortbeforehistory/finalattachedsnapshot/ACK.Cancelednative199unique/1missing,statsinvalid;postcleanupcontextRX[4,100,100]/TX[1,0,0],metadatareset0.NOTqualifiedlosslessresult. CleanXDP/pktgen/PCS/processes/leasesreleased,KD08retained. Evidence kd08-control-trace-v1-2026-10-25/audit.json.NextownedUARTparallelpreGENscheduler,notunchangedretry.

2026-10-25 KD08parallelcontrolv2hardwarePASS:200/200unique,0TXdrops,RX[2,102,100]/background4within16;2sourceproofsqueue1PASS,attachednativeACK/stats/NIC/rawUARTreplayPASS,TXlinkrestartinactive0. OwnedUARTpreGENready4ms,end3.656sbeforefixed20sdeadline,unfrozenhistoryexpected. 144artifacthashesPASS,cleanXDP/pktgen/PCS/process/leasesreleased,KD08retained. ONEfinitepass—notoldintermittentlossfix;V1threebaselinewindowsvsV2two. Evidence kd08-control-trace-v2-2026-10-25/audit.json.

### KD08 actual FIFO, equal-average burst schedules — 2026-10-25

GHDL4.1/LLVM18.1.8 on Dell: 15/15 cases PASS with actual KD08-pinned FIFO/trace
sources, functional RAM,4KiB/W8-to-byte/16descriptors. Every synthetic schedule
contains200 frames over5ms (aggregate40kpps). Groups1/2:200received/0dropped;
groups4:134/66,8:75/125,10:60/140, identical across output phases0/3/7ns.
Byte-exact payload/order/length, whole-frame conservation and first-reject trace
checks passed. The modeled consumer adds only ideal24cycle framing gaps.
This demonstrates sensitivity to queue-input burst shape at fixed average;
it does not prove physical two-source arrival timing, upstream accumulation or
the cause of the historical intermittent20k control loss. No HW access.
Reproducer/raw logs/source pins: evidence/fifo-pacing-burst-v1-2026-10-25.

### Two rate-limited ingress FIFOs → arbiter → egress —2026-10-25

Dell GHDL4.1/LLVM18.1.8:12/12 selected-component cases PASS. Actual KD08 FIFO,
trace and packet arbiter pins verified. Each input byte stream sends100 MTU
frames at mean20kpps, within-group at no more than1Gb/s+framing budget, with
compensating idle. Aligned groups1/2/4/10 yield respectively200/150/125/110
received out of200, and0/50/75/90 egress drops, across phases0/3/7ns.
Zero ingress drops; all200 forwarded by arbiter. Byte payload, lengths,
per-source order and whole-frame conservation PASS. Batch4/10 first-unsafe
134/135 verified; no artificial egress pause. Shows a possible mechanism in
these stages, not full MAC/PCS/fabric behavior or cause of historical EKF loss.
Evidence/reproducer: evidence/fifo-two-ingress-burst-v1-2026-10-25.

### Full3 L2 RTL same-average grouped fan-in —2026-10-25

Dell GHDL4.1/LLVM18.1.8:8/8 cases + independent replay PASS. Existing production
switch_systemP3/W8/4KiB, learning enabled/CPU masked, native CRC/parser/FDB/TX,
no forced TX_READY pause; synthetic GMII source groups1/2/4/10 at the same
20kpps/source over5ms, each100MTU. Both RX phases0/3 give respectively200/150/
125/110 received and0/50/75/90 data-only TX drops. Ingress RX[1,101,101] includes
warmup, zero ingress/CRC/PHY errors. Byte payload/FCS/length/per-source order,
no duplicate/other-port/CPU forwarding and200-frame conservation passed.
All6 congested cases supply complete33-row frozen Wishbone histories, first-
unsafe consistent with lifetime metadata. Audit verifies201 KD08 snapshot source
pins and300 independent zlib FCS fixtures. Simulated queue credit states differ
from the earlier hardware overload capture; no historical20k loss root-cause
claim. Functional RAM, no PCS/GTP/link-loss/physical timing validation here.
Evidence scripts/reproducer: evidence/switch-grouped-fanin-v1-2026-10-25.

### Passive RX spacing standalone prototype —2026-10-25

GHDL4.1/LLVM18.1.8 directed and changing-source snapshot benches PASS. Nine exact
EOF interval/threshold boundaries; TARGET-1/TARGET/TARGET+1/oversize saturation;
first/middle/termination/idle errors; cumulative bins/lifetime minimum; async held
and stopped-clock invalidation, partial-tail isolation; reduced4-bit timer expiry,
maximum interval, coincident matching EOF and recovery; stopped-clock global reset.
62 coherent mailbox captures during200 synthetic frames, final199 pairs. No CRC/
source-identity qualification by this monitor. Generic mailbox intentionally stays
BUSY without fresh data while source clock stopped; bounded integration timeout
is pending. No production port/CSR/UART integration or hardware/CDC signoff.
Evidence: rx-spacing-unit-v2-2026-10-25; initial v1/source copies retained.

### Optional RX spacing DEV9 integration —2026-10-25

GHDL4.1/LLVM18.1.8 on Dell: bounded CSR and full2-switch off/on byte-cycle
comparison PASS.24halves/coherent frozen payload, invalid zeroing, stopped-clock
timeout, busyreject/lateACK/cancel/recovery, strobes/window isolation/globalreset
passed. FullP2/W8/4KiB clone comparison forwards four64-byte-FCS frames with exact
payload/FCS/counts; RX1→TX0 continues while RX0 clock is stopped and its snapshot
times out. Other-port snapshot works; resumed RX0 retains lifetime EOF totals.
Monitor defaults OFF; no UART/platform/bitstream change. V1 testbench-only compile
failure preserved, V2 functional PASS preserved, V3 registers local mailbox reset
and prioritizes cancel, repeats both benches PASS. No physical CDC/timing signoff.
Evidence: rx-spacing-integration-v3-2026-10-25/audit.json, includes prior attempts.

### Guarded RX interval event admission —2026-10-25

Reset-domain review found2112 retained counter FF CE cones dependent on separate
pairing reset. Added two-stage guard and three-stage event staging/quarantine;
count updates delayed3RXcycles and in-flight diagnostic tokens can be discarded
around invalidation. Windows with source hold/wait/invalidation must be rejected.
Native RX counters remain packet-count authority. GHDL unit-v4 directed/snapshot
PASS including8invalidation phases,200frames/199pairs/63coherent snapshots;
integration-v4 CSR/full2switch off/on byte-cycle comparison PASS. Unit-v3 failure
preserved: duplicate testbench settle wait caused an incorrect expected interval;
RTL identical in failed/passing attempts. Paired Vivado netlist-v2 verifies zero
independent-reset CE startpoints for all2112 counter FFs and6guard synchronizer
connections. No hardware/physical timing or whole-board CDC success claim.

2026-10-25 optional RX spacing reader mixed-language regression: actual
DEV9 VHDL coherent mailbox/CSR and Wishbone bridge to generated Migen poller
PASS on Dell Vivado2025.2 XSim (xc7a200tffg1156-3 simulation target only).
Exact12x64bit payload, physical port2 isolation, stopped source -> bounded bank
timeout/zero invalid data, source resume -> fresh generation PASS. Baseline
18db940 plus frozen source pins. Evidence rx-spacing-mixed-v2-2026-10-25/audit.json;
v1 missing-GCC elaboration failure retained, identical sources passed using
pre-existing private runtime. Not UART/physical CDC/timing/hardware qualification.

2026-10-25 KD09 UART prototype: atomic1371byte serializer/strict host decoder
PASS sampled serial bits at divisors4/7; shared-bus5mock-acquisition pipeline
PASS independent counter/trace/RX1 faults, busy-start block and recovery.
Baseline273963c plus frozen inputs; no FPGA synthesis in these Migen tests.
Evidence kd09-uart-v1-2026-10-25/audit.json. Initial negative test mistakenly
mutated legal generation byte; corrected reserved-header mutation, old failed
test retained; serializer/decoder unchanged.

Actual VHDL banks/trace recorder -> generated Migen KD09 collector/serializer ->
sampled UART -> strict host decoder PASS Dell Vivado2025.2 XSim (xc7a200tffg1156-3
simulation target only).5packets6855bytes, exact12RXwords/bank, clock-stop errors
RX1/trace with base validity preserved, source resume/trace reset, independent
counter failure, sequences/checksums/7byte stream replay PASS. Marker2.890476ms,
watchdog4ms clean; source/remote hashes and logs retained. Evidence kd09-mixed-
v1-2026-10-25/audit.json. Synthetic live RX words; no actual monitor/traffic,
physical CDC/timing/resource/hardware qualification. Existing KD08 unchanged.

2026-10-25 optional KD09 panel integration: defaultOFF generated Verilog is
byte-identical to retained KD08 panel HDL SHA33ba2007...1e7948f; enabled mode
adds3passive RX-reset observations. Reproducible separate-process generation
checks6PLL/3GTP/common blocks unchanged, RX-domain secondFDPE/PLL LOCKED and
SYS RX-init request observations consumed only by switch_system diagnostic input.
Source graph checks PASS (panel revision898740a), not physical CDC qualification.

Full3SFP/CPUdisabled/W8/4KiB/KD09 candidate completed Vivado2025.2 synthesis and
route on Dell. Measured resources/timing in panel3-kd09-rxspacing-v1-2026-10-25;
internal setup/hold/Gray bounds PASS, exact routed counterCE/reset inventory PASS
2112counterFF/6guards. Raw CDC/reset/trace RAM/control review and live harness
extension remain pending before deployment. No hardware changed. Helper parser
failures ('Fully Routed' vsactual'Routed', optional LUT-label star) archived and
corrected against actual report labels, not by modifying implementation outputs.

2026-10-25 KD09 exact routed digital CDC/reset/trace-RAM review: PASS new6reset
endpoints,9LUTfunctions,18preset-only receivers,108Boolean assignments;2124new
DEV9 held->data paths (708perport) under retained bounds.4traceRAMs/84WE,EN,RST,
ADDRcontrol startpoint rows have0FDCE/FDPEsources;REQP1839zero. Exact two-DCP
native statistics bit19->39 representative review PASS18selected FFs/54D,CE,
reset input functions plus clock/init/leafmetadata; not whole-chip formal proof.
First helper assumption (net2124new payload paths implies2124new destination
names) failed on6native representatives, preserved and explicitly investigated.
No RTL/constraint/output edits, global CDC waiver, hardware or bitgen. Toolchain
Dell Vivado2025.2/4threads/xc7a200tffg1156-3,3SFP/W8/4KiB/CPUdisabled/KD09,
source898740a + exact DCP pins. Evidence panel3-kd09-rxspacing-v1-2026-10-25/
cdc_reset_review.json and native_stats_alias_review.json. Host harness pending.

2026-10-26 KD09 host capture/window PASS:11schema/freshness negatives,
7dirty/inconsistent windows, independent native/RX validity, wrap and idle/no-new-
samples. Real child/pipe/PTY6modes including115200baud-paced chunks, cancel,
truncated/checksum/invalidbank/counter-reset rejection and tty/exclusivity restore.
USB identity/lease mocked, unexpected hardware opens rejected. Minimal legacy
bundle without new9dependencies imports successfully;7legacy suites and6pre-I/O
CLIguards PASS. Analytic1371B119ms/1Hz/3s capacity model separately labelled,
not a hardware latency measurement or native traffic-harness qualification.
Baselinee0c477b+exact hostsource pins. Evidence kd09-host-capture-v1-2026-10-26/
result.json. No board access/programming; raw replay/native9backend stillpending.

## KD09 host harness — 2026-10-26

Twelve offline host regression suites PASS: explicit KD09 raw-byte replay, source-proof admission, owned UART scheduling/cleanup, and KD05–KD08 compatibility. Evidence: [result](evidence/kd09-harness-v1-2026-10-26/result.json). Synthetic/mocked inputs only; no hardware or packet-loss signoff. Dedicated KD09 backend still requires a qualified leased deployment runner.

## KD09 complete executor/deployment preparation — 2026-10-26

Seventeen offline suites PASS ([evidence](evidence/kd09-deployment-v1-2026-10-26/result.json)). Clean/dirty RX measurement crossed with lossless/lossy native results; losses rejected, link transitions rejected after cleanup, invalid preflight rejected before launch. Explicit9 single-source CLIs and frozen one-shot deployment verified offline. No physical traffic or deployment.

## KD09 physical three-SFP smoke — 2026-10-26

24/24 finite forwarding cases PASS; three passive RX monitors each observed two1514Bframes and one interval. Raw UART9 replay PASS, no new CRC/PHY/queue errors or TX link/reset/inactivity. Smaller/background frames caused expected RX invalidations; whole-window spacing-clean is false. This is functional smoke, not burst/load qualification. KD09 retained in SRAM; leases released. [Audit](evidence/panel3-kd09-smoke-v1-2026-10-26/audit.json). Original20k intermittent loss remains unresolved.

## KD09 physical two-source control — 2026-10-26

One finite requested20kpps/source control:200/200unique,0missing/duplicate/reorder/malformed/overflow. Both fresh1000frame source proofs queue1 PASS, rawUART/native/ownership/deadline replay PASS. Source RX monitors each recorded100matching frames/99pairs, no invalidation/error/expiry increments; new lifetime minima1538localcycles (~12.304us nominal). Whole-window quality false from destination background. This supports nonuniform ingress spacing, not attribution or a fix for historical losses. KD09 retained; leases released. [Evidence](evidence/kd09-control-hardware-v1-2026-10-26/README.md).

## KD09 strict pressure preparation — 2026-10-26

16 offline suites PASS, including mandatory complete frozen first-reject history,8bad-history cases, owned scheduling, complete executor/conservation and legacy control regressions. Two100-frame/requested80kpps sources; native deadlines/pins unchanged. Synthetic/fixture tests only; [evidence](evidence/kd09-pressure-preparation-v1-2026-10-26/result.json).

## KD09 physical pressure/history — 2026-10-26

One2x100/requested80kpps-source pressure:107unique,93missing,93destination data-only overflows; complete56row/session12 first-reject history. No new native CRC/PHY/ingress FIFO errors or TX link/reset/inactivity. SourceRX each99pairs,98below2000cycles,zero invalidation/error/expiry delta; old1538cycle minima retained, not pressure minima. Fixed20s/ACK10s/300msreserve maintained. KD09 retains expected sticky overflow93/history; leases released. [Evidence](evidence/kd09-pressure-hardware-v1-2026-10-26/README.md). Recovery without reset remains pending.

## Post-cleanup state correction and recovery protocol — 2026-10-26

Raw final-ready replay shows output0 link/reset-request+1 during owned AF_XDP teardown, metadata0 and trace invalid/error5; lifetimeoverflow93 retained. Pressure/56row history PASS was before detach and remains valid. No-reset recovery is NOT_RUN. A distinct attached pre-ACK two-probe protocol is documented; pure budget boundary+9negative tests pass, executable hooks/probe qualification still pending. [Plan and evidence](evidence/kd09-attached-recovery-plan-v1-2026-10-26/README.md). No further HW actions.

## Attached recovery software components — 2026-10-26

22offline suites PASS: kernel-probe/environment mocks, after-settled-baseline/pre-ACK hooks, shared observer arming, frozen counter interval and legacy regressions. Calibration is after baseline and included in unchanged RX/background bounds; observer starts before calibration, preserving capture end. No HW actions; coupled runner/deployment qualification remains pending. [Evidence](evidence/kd09-attached-recovery-components-v1-2026-10-26/result.json).

## Combined attached recovery qualification — 2026-10-26

24 offline suites PASS, including coupled real executor/backend with mocked I/O and10negative paths, explicit runner/deployment guards and calibration-inclusive bounded RX accounting. Failed synthetic raw-tail builder preserved/fixed using production framing parser. One-shot bundle frozen; physical recovery NOT_RUN until a fresh leased attempt. [Evidence](evidence/kd09-recovery-qualification-v1-2026-10-26/result.json).


2026-10-26 KD09 attached recovery: ONE physical attempt and independent raw replay PASS. Fresh1000-frame source proofs each; pressure104/200unique,96missing/output0overflow+96 with10bounded background ingress;36-row frozen history. Two byte-exact recovery probes passed before ACK under same AF_XDP owner, no new overflow/link/reset/inactive event. Cleanup subsequently clears local history; not sustained qualification or historical loss resolution. Evidence: [report](evidence/kd09-recovery-hardware-v1-2026-10-26/README.md).

2026-10-26 offline KD09 queue comparison: both original result sets SHA-checked, histories agree with independent audits; first unsafe-to-reject47and37cycles. Actual fixture plus6corruption cases PASS. No HW access. Sustained qualification remains DESIGN ONLY; see docs/KD09_SUSTAINED_QUALIFICATION.md.

2026-10-26 ONEphysical1s20kstage FAIL: native20000/20000lossless, kernelgeneration1.000085s, rawRX[3,9,20010],noTXoverflow/link/reset; background22>16. No5sstage/no retry. CleanupPASS/leasesreleased. Failedtrial ACK/admission receipts missing (success-onlysave); rawnative/UART retained, no fullACKreplay claim. Evidence [report](evidence/kd09-single-hardware-v1-2026-10-26/README.md). Nextoffline failedreceiptpreservation/backgroundanalysis.

2026-10-27 ONE no-generatorAF_XDPlifecycle diagnostic PASS/rawreplayPASS. Native1sidle0frames, observer25recordsallafterdetach:17EKFoutgoingIPv4/IPv6 +8forwardedbroadcastobservations. DHCP/mDNSporttuples/ICMPv6identified; notexactattributionofhistorical22. NoHWloadretry/configchange. CleanupPASS/leasesreleased. Evidence [report](evidence/kd09-idle-hardware-v1-2026-10-27/README.md).

2026-10-27 ONEdisconnectedquiesce attempt REJECTED_BEFORE_MUTATION: enp21s0disconnected,23/25connectingIPconfiguration/UUIDs;18readonlycommands/nojournal/noapply. IndependentreplayPASSforrefusal,NOTquiet/restorationPASS. Cleanup3linksUP/noXDP/promisc0/PCSready/leasesreleased. Evidence [report](evidence/kd09-disconnected-hardware-v1-2026-10-27/README.md).

2026-10-27 ONEreadonly3samplemonitor completed/independentreplayPASS, resultNO_STABLE_ELIGIBLE_BASELINE_OBSERVED(all30/70/70); no mutations/retry/loadadmission. CleanupPASS/leasesreleased. Evidence [report](evidence/kd09-stability-hardware-v1-2026-10-27/README.md).

2026-10-27 ONEconfiguration-onlyfixturetransaction physicalPASS/rawreplayPASS:20squiet0kernel/FPGAframes,0socketdrops/TXoverflow/linkreset,12apply+12reverseundo,2strictconfiguration/profilehash/managementchecksPASS. FirstIPv6tentativeruntimechange reported, exact_runtime_restoredfalse. Finalclean/leasesreleased. Evidence [report](evidence/kd09-fixture-hardware-v1-2026-10-27/README.md). No5s/loadadmission.

2026-10-27 ONEquiesced1s20kphysicalPASS/rawreplayPASS:20000/20000unique,0sequence/native/CRC/PHYerrors,rawRX[0,0,20000],TXoverflow0/background0,nonewlinkreset/inactive,kernel1.000101s.12undo/2configprofilemanagementchecksPASS,finalclean/leasesreleased. Evidence [report](evidence/kd09-quiesced-hardware-v1-2026-10-27/README.md). EligibletoPREPARE5sstage,notyetHWadmitted.

2026-10-27 ONEquiesced5s100k:trafficPASS/independentrawreplay100000/100000,0errors/loss/overflow/background/linkreset,kernel5.000057s. WHOLETRIALFAIL_RESTORATION(newlyactiveUUIDsnotactiveinbaseline).12undosdone;leaseshelduntiladditionalreadonlyverificationprovedUUIDsconfiguredbefore/samefilehashes,policy/managementrestored,finalclean. Thenleasesreleased. OriginalFAILretained. Evidence [report](evidence/kd09-quiesced-five-hardware-v1-2026-10-27/README.md). No nextphysicalstageadmitted.

2026-10-27 ONEV2no-generatorfixture physicalPASS/rawreplayPASS:PRE_OPERATIONcatalogs,20s0kernel/FPGAtraffic,12undo,2knownconfiguredUUID/profilebytes/managementrestorechecksPASS;dynamicIPv6reported,exactruntimefalse. CleanupPASS/leasesreleased. Evidence [report](evidence/kd09-fixture-v2-hardware-v1-2026-10-27/README.md). Historical5swholeFAILunchanged/no100kloadrepeat.

2026-10-27 ONE80kV2 physicalPASS/independentrawreplayPASS:100000/1000001514Bunique,0loss/errors/TXoverflow/background/newlinkreset/inactive,kernel1.250368s@requested80kpps.12undo/2V2catalog-profilebytes-managementrestorePASS,exactruntimefalse.3NICUP/noXDP/promisc0/nochildren/pktgen/PCSready,leasesreleased/reacquirePASS.NoFPGAwrite/reset. [Evidence](evidence/kd09-high-rate-hardware-v1-2026-10-27/README.md). Finite1.25s only,not sustainedwire-rate/full11/CPU signoff;old5swholeFAILunchanged.

2026-10-27 ONElong800kV2physicalPASS/rawreplayPASS:800000/8000001514Bunique,0loss/errors/overflow/background/linkreset/inactive,kernel10.000261s@requested80kpps.35sRX/privateACK;20squiet/12undo/2V2catalog/profilebytes/managementrestorePASS,exactruntimefalse. Final3UP/noXDP/promisc0/nochildren/pktgen/PCSready,allleasesreleased/reacquired. NoFPGAwrite/reset. [Evidence](evidence/kd09-long-hardware-v1-2026-10-27/README.md). Onefinite10s single-source,notfull11/CPU/duplex/wiretiming signoff.

2026-10-27 ONEcyclicattemptFAIL_BEFORE_GENERATOR:3cal+3proofPASS,3RXstarted,validrawbaseline linkmask[7,0,0]=>LinkNotReady. No2.4Mgenerator/no cycle trafficPASS.12undo/2V2restorePASS,final3UP/noXDP/promisc0/nochildren/pktgen/PCSready,leasesreleased/reacquirePASS. RootcauseUNKNOWN/noautomaticHWretry/FPGAwrite/reset. [Evidence](evidence/kd09-cycle-hardware-v1-2026-10-27/README.md).

2026-10-27 ONEboundedsettlingcycleFAIL_AFTER_FIRST_ACK:baseline0DOWN/1stable,ONE2.4Mgenerator/rawRX800kEACH/TXoverflow0/noNEWlinkresetinactive. FirstACKnativeexpectedXDPdetach conflicts with unconditionalALLownercheckbefore nextACK; native sequences/results incomplete=>NOlosslessPASS.12undo/2V2restore/finalcleanupPASS/leasesreleased. NoFPGAwrite/reset/retry. [Evidence](evidence/kd09-cycle-settling-hardware-v1-2026-10-27/README.md). NextOFFLINEACKstatefix/tests.

2026-10-27 ONEcycleV3PHYSICALPASS/wholeindependentreplayPASS:800k1514B/source2.4Mtotal,3PASS_SEQUENCES/nativeRC0,0loss/errors/overflow/background/newlinkresetinactive. Requested80kpps/source,kernel10.000224/.000057/.000263s. Preload0DOWN/1whole stable/archivebothPASS;3ACKphasepending/expecteddetachPASS.12undo/2V2restore/finalclean/leasesreleased+reacquirePASS. NoFPGAwrite/reset/retry. [Evidence](evidence/kd09-cycle-ack-fixed-hardware-v1-2026-10-27/README.md). PriorFAILsretained;finite10s3portonly/notfull11/CPU/smallframe/wiretiming.

2026-10-28 ONE60BPHYSICALPASS/wholeindependentreplayPASS:100k/100kunique60B/6Mbytes,0loss/sequence/native/CRC/PHYerrors/overflow/background/linkresetinactive,kernel1.250059s@requested80kpps.12undo/2V2restore/finalclean/leasesreleased+reacquirePASS. NoFPGAwrite/reset/repeat. [Evidence](evidence/kd09-short-hardware-v1-2026-10-28/README.md). Finite1.25ssingle-sourceonly/notminframewire-rate/multiportshortframe.

2026-10-28 ONE512BPHYSICALPASS/wholeindependentreplayPASS:100k/100kunique512B/51.2Mbytes,0loss/sequence/native/NIC/CRC/PHYerrors/overflow/background/newlinkresetinactive,kernel1.250056s@requested80kpps.12undo/2V2restore/finalclean/leasesreleased+reacquirePASS. NoFPGAwrite/reset/repeat. [Evidence](evidence/kd09-medium-hardware-v1-2026-10-28/README.md). Finite1.25ssingle512Bonly/notwire-rate/cyclic/longduration.

2026-10-31 KD09 ONE physical two-to-one contention/recovery V2 PASS, independent
whole archive replay PASS_REPLAYED_CONTENTION200000_PARSER_V2_CONFIGURATION_RESTORED.
200koffered1514B@80kpps/source;101593unique+98407missing exactly98407output0 drops;
RX[0,100k,100k]/background0/integrity+NIC+PHYerrors0/noNEWlink/reset/inactive.
Two attached60B recovery probes byte-exact/RX[0,1,1]/overflow0 beforeprivateACK.
12undo/2V2configurationrestore/final3UP/noXDP/promisc0/nochildren/pktgen/PCSready;
ALLleasesreleased/reacquirePASS. NoFPGA/reset/persistentwrite. V1parserFAIL remains.
Finite1.25s only, notfairness/longduration/full11portCPU/wirelatency. Consolidated
11archives independently replay:7wholePASS/4preservedFAIL. Authorized stage COMPLETE.

2026-11-04 KD09 ONE10s2-to-1 physical contention/recovery PASS, whole independent
PASS_REPLAYED_LONG_CONTENTION1600000_V2_CONFIGURATION_RESTORED.1.6Moffered1514B
80kpps/source;812743unique+787257missing exactly787257output0drop delta, RX
[0,800k,800k]/background0/sequence+native+NIC+PHYerrors0/noNEWlinkresetinactive.
Both attached60B recoveryprobes byte-exact/RX[0,1,1]/overflow0/privateACK/EOF/exit0.
12undo/2V2restore/final3UP/promisc0/noXDP/nochildren/pktgen/PCSready/ALLleases
released/reacquirePASS. NoFPGA/reset/persistentwrites/retry.98offline controls
preceded frozen1301files.12archive replays8PASS/4preservedFAIL.10s stage COMPLETE;
no multi-minute/hour/fairness/full11portCPU/wirelatency claim.
