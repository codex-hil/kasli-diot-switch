# Continuation checkpoint — 2026-10-20, RXER-v1

Repository at entry:71db9d8, clean. Target remains11 physical ports plus logical
CPU, excluding SFP3. Other projects and all device state remain unchanged.
Coordination rules were read; no HW access or lock acquisition was attempted.

Completed in this continuation:

- Reproduced a valid-FCS frame with PHY RX_ER escaping to CPU at5452ns.
- Added frame-scoped frontend error capture through preamble/SFD,data/FCS and
  the first termination cycle, preserving isolated-idle and reset semantics.
- Added an RX-domain explicit abort to the adapted SatCat5 frame checker, using
  its existing CRC engine's matched error pipeline. No data/CRC bit manipulation,
  global queue reset or own switching fabric. CPU/public top interface unchanged.
- All5 final regression groups PASS:6 checker widths,2+CPU learning/flood,
  11+CPU learning with all egresses/CPU scored, and existing asynchronous2+CPU.
  Minimum-IFG good recovery, no rejected-source FDB learning, idle errors and
  reset while DV remains asserted are covered. Source hashes and exact logs are
  in evidence/rxer-test-manifest.json and evidence/rxer-test-results.json.
- New Vivado2025.2 synthesis and route complete on xc7a200tffg1156-3 for both
  modes. Learning28966LUT/28850FF/24BRAM,WNS+.258/WHS+.061ns;flood26792/
  27191/24,+.472/+.049ns. Both pass resource limits,sys-clock wiring,endpoint
  CDC review,5ns datapath/4ns skew bounds and ignored-exception checks.
  The88 raw reviewed Critical findings per mode remain retained, not waived.

Current qualification is evidence/rxer-qualification.json. CDC-v3 reports are
historical, not substituted for changed-source measurements. Product acceptance
remains NOT_PASSED: no board-safe top,startup,physical media or real SoC proof.

Physical-test blockers remain:

1. No exact external-switch model/uplink or actual EKF CPU/full PCIe inventory
   supplied; I210 identification remains tentative. VLAN/PCIe planning tools
   from the previous continuation are ready but do not measure the equipment.
2. No qualified identity/control profile of this DIOT specimen: populated I2C
   expander,clock/SFP startup and Realtek/SFP mode still need confirmation.
   Do not infer identity or ownership from another Kasli or the KASLI01 lease.
3. Benchmark top retains temporary logical I/O; do not generate/load it as a
   board release or bypass physical pin/voltage/startup/DRC gates.

Next safe,already-authorized offline step: implement the remaining wide
CRC/PHY/drop/overflow/link/FDB diagnostics with precise counting semantics and
source-domain capture. Preserve the existing Wishbone/CPU ABI and standalone
forwarding; add negative/count-conservation tests and remeasure the full
subsystem after RTL changes. In particular distinguish PHY-aborted valid-FCS
frames from actual CRC failures, and avoid double-counting one dropped frame
when several causes apply. Timed aging and actual SoC integration also remain
open in ACCEPTANCE_STATUS.json. Physical blockers do not block this offline work.

Follow-up2026-10-20: audited diagnostic event sources and recorded the counting
contract in DIAGNOSTICS_DESIGN.md. Added an isolated, unintegrated source-domain
64-bit event-bank prototype and passing GHDL test (10286ns,1025 simultaneous
consecutive events,stable snapshot,rollover/reset/recovery). No switch HDL or CSR
ABI changed; RXER-v1 remains the current implementation qualifier. Next safe
step is integrating source events and snapshot request/completion semantics,
followed by conservation tests and fresh full-subsystem implementation reports.

Follow-up: explicit freshness mailbox prototype added and tested with independent
10ns/14ns clocks.20 requests have coherent payloads/exact generation increments;
a stopped source never falsely completes, busy requests are ignored, restart
completes once, and global reset cancels a pending transaction with stopped source.
Log evidence/diagnostics-snapshot.log. Still unintegrated: connect live counters
or capture-before-ack, implement CSR completion semantics and source event taps,
then conduct full source/conservation/CDC/resource/timing qualification. No HW
access, external project changes or updated switch resource claims.

Follow-up: connected live64-bit event totals directly to the freshness mailbox
in diagnostic_event_bank (prototype only). Source reset has synchronized release;
link/admin changes cannot implicitly reset lifetime totals. Combined independent-
clock test PASS at8226ns:20 fresh advancing banks, exact final scoreboard
conservation beyond255 simultaneous events, stable published reads, stopped-clock
persistence and global reset. Full three-part regression log:
evidence/diagnostics-event-bank.log. No switch_system/CSR or measured switch HDL
changes. Next safe work: implement/test ConfigBus request/completion and split
64-bit reads, then instrument actual source events and run full qualification.

Follow-up: ConfigBus diagnostics frontend prototype implemented (defaultdevice4,
not attached to switch_system). Status/valid/generation,64-bit low/high readout,
counter count/version and byte-qualified request/W1C rejected flag are tested.
Unmapped reads error; other devices remain idle; busy request rejection wins
simultaneous clear. Four diagnostic regression groups PASS, CSR unit566ns, log
evidence/diagnostics-cfgbus.log. First compile exposed missing upstream package
prerequisites; runner now analyzes those dependencies into its isolated library.
Next: end-to-end ConfigBus+real event bank and Wishbone transaction tests, then
actual source event taps and new full11-port+CPU Vivado/CDC qualification.
No hardware or external project access; board identity/startup blockers persist.

Follow-up: full existing Wishbone bridge -> ConfigBus diagnostics -> real mailbox
-> real lifetime counters simulation PASS at7486ns. Exact independent399-event
conservation/channel, split reads and generation, polling while source stopped,
busy rejection/W1C, restart, unmapped read error, absent-device timeout and reset
cancellation/recovery covered. All five diagnostic groups rerun PASS; log
 evidence/diagnostics-wishbone.log. Actual switch top remains unchanged.
Next safe step: instrument real packet source decisions, integrate device4 and
counter banks, conservation-test CRC/PHY/queue/FDB semantics, then fresh complete
Vivado resource/route/CDC qualification for both11-port+CPU modes. No HW access.

Follow-up: real adapted fifo_packet event test PASS at7665ns with independent
8ns/14ns clocks and a full two-descriptor queue. Exact packet conservation:
8offered=2byte-exact drained+4native ingress overflow+2explicit integrity reverts.
Reverts while full do not double-count overflow; blocked bytes do not inflate
counts. Evidence diagnostics-fifo.log, runner test_diagnostic_fifo.py uses the
prepared accelerated library with binding errors fatal. No existing switch HDL
changed. Next: checker/FIFO source-aligned diagnostic taps; do not OR pulses
from different pipeline stages (different frames can overlap). Continue actual
switch integration and fresh whole-subsystem qualification after source tests.

Follow-up: native real frame-checker outputs now exercised with64-bit counters
in a derived scored test fixture. Six widths1/2/4/8/16/64 PASS:12 decisions=6
accepted+6 rejected,1CRC+5other integrity. Combined PHY+badFCS frame counts one
reject and one CRC. Logs diagnostics-checker.log. Separate PHY counter still
needs matched abort flag: BADFRM is not equivalent to PHY and CRC reason has
priority. No existing checker/switch sources modified. Next safe step is adding
independent aligned integrity diagnostics to the adapter generator and RX path,
then actual per-port bank/CSR integration and full-source requalification.

Follow-up: adapter generator/checker now expose independent diag_valid/PHY/CRC
at native CRC EOF before output/FCS stripping. Six-width diagnostic tests PASS:
12EOF,6PHY,1CRC,6reject,6accept; combined causes preserve one rejected frame.
Unchanged-map six-width frame-abort regression PASS and rebuilt full fast-library
switch-directed compile PASS. Outputs not yet attached through RX/core to banks.
Current changed checker source requires fresh full-subsystem qualification;
README/ACCEPTANCE_STATUS updated to avoid applying old frozen RXER-v1 results.
Next safe step: wire source events to per-port banks/CSR, conservation-test actual
switch path, then synthesize/route both modes with strict CDC/resource checks.
No HW or external project access. Physical board identity/startup blockers persist.

Follow-up: generator exports five source-clock RX events through switch_port_rx
and flat regular-port switch_core output. Bit0checked EOF,1PHY,2CRC,3final explicit
revert,4native queue overflow. Core output slices are in each port RX clock, not
system clock. Test actual checker+RX FIFO path widths1/4/16 PASS:12EOF,6PHY,1CRC,
6reverts,0overflow,6output boundaries. Full switch-directed fast elaboration PASS.
Logs diagnostics-rx-path.log and diagnostics-rx-taps-compile.log. Actual per-port
banks/device4 still not attached in switch_system. Next safe step: integrate
those source-domain banks and CSR with global lifetime reset, then actual switch
conservation tests and complete Vivado resource/timing/CDC requalification.
No HW or external project access; board identity/startup blockers unchanged.

Follow-up: actual switch_system now attaches5x64-bit RX counters/mailbox per
physical+CPU port and ConfigBus device4 windows16words/port. Moved synthesizable
prototype modules to rtl/, updated test paths; added BASE_ADDR/WINDOW_WORDS and
adjacent-bank CSR isolation test. Five primitive/CSR/bridge groups PASS; whole
fast switch-directed elaboration PASS. No whole-subsystem implementation PASS.
At checkpoint, W4/P2 directed traffic test is running in exec session68685;
log evidence/diagnostics-system-directed-2.log. Read/poll that job before starting
another library rebuild or claiming its result. It requires no HW/locks.
Next safe step: finish current traffic test; add actual switch device4 read/count
checks, qualify new mailbox endpoint patterns/timing constraints, and rerun full
Vivado synth/route/resource/CDC for both11physical+CPU modes. New modules still
cover RX only; TX/byte/link/FDB counters remain open. No hardware access occurred.

Follow-up: previous full P2/W4 integrated directed traffic test PASS at159493ns.
Added actual switch counter acceptance fixture retaining byte scoreboards and
Wishbone reads of physical/CPU banks, including admin-reset retention. **New
fixture FAILED** at86469ns with snapshot status/timeout; do not call integrated
diagnostic readout qualified. Failure retained as diagnostics-system-counters-2-
before.log. No RTL fix inferred from primitive tests. Added status/port detail
and started sequential debug rerun in exec session23713, log
 diagnostics-system-counters-2-debug.log. It is safe offline; poll this session
before rebuilding the library. Need diagnose actual bank clock/request/status
and fix, then rerun positive/negative acceptance before implementation reports.
New helper compile_diagnostic_system.py regenerates and atomically publishes the
scored fixture against the prepared fast library. Full traffic-only PASS does
not override the actual counter-read failure. HW remains untouched.

Follow-up: debug status was6 (fresh+sticky rejected,not busy), not an actually
hung snapshot. Added no-false-rejection assertion to connected Wishbone test:
FAIL5246ns before fix. Cause is delta-order mismatch between raw clk mailbox and
forwarded cfg_cmd.clk frontend. Integrated mailbox now uses cmd.clk exactly;
connected Wishbone fixture updated likewise. All five primitive groups PASS
including fresh no-rejection and deliberate busy-rejection tests. Retained logs
 diagnostics-clock-before.log/after.log. Whole fast switch rebuild is running in
exec session84517 (diagnostics-clock-system-compile.log). After it finishes,
compile_diagnostic_system.py then rerun diagnostic-system P2/W4 and inspect all
counter banks/admin-lifetime assertions. Do not claim whole-switch PASS yet.

Rebuild84517 completed PASS. Fixed whole-switch counter fixture compiled and
retest started in exec session64977, log diagnostics-system-counters-2-fixed.log.
Poll that test next (no library rebuild while it runs). No whole-switch counter
PASS is claimed at this checkpoint. Worktree source fix is committed with both
negative and positive connected-unit evidence; HW remains untouched.

Follow-up: fixed actual switch diagnostic fixture64977 completed PASS at90021ns.
Exact physical0/1 andCPU2 counters, fresh generation and admin-lifetime retention
all pass; log diagnostics-system-counters-2-fixed.log and source hashes
 diagnostics-system-fixed-inputs.json. No expected count/assertion was relaxed.
Started Vivado2025.2 full11physical+CPU learning SYNTH-ONLY build in exec session
27726, log full-11-rxdiag-v1-learning-synth.log. Label11-rxdiag-v1-learning-real,
input11-rxdiag-v1-learning, frozen manifest/snapshot exists in its evidence dir.
Poll that job next; when synthesis completes, run scripts/check_resources.py on
synth_utilization.rpt BEFORE route. Then review new mailbox CDC endpoint/timing
patterns and route with strict checks. Do not reuse old RXER-v1 reports. Flood
remeasurement and11-port diagnostic/congestion tests remain pending. No HW.

Follow-up: 11-rxdiag-v1-learning-real full synthesis PASS budget:33745LUT,
41588FF,24BRAM36,0DSP,11GTP,22BUFG,7PLL,6MMCM (Vivado2025.2,xc7a200tffg1156-3).
Digest f5cb4b9c2f851f4f7b15655e84f4566446ee88b363e2db89c27adc69e1c4560c.
Synthesis audit63226 complete. Reviewed3520 new lifetime held-bus CDC15 paths
with strict samebank/samebit/depth/exception matcher; wrong-bit/wrong-port
negative checks PASS. Raw88Critical retained, no unknown endpoints. No physical
signoff yet. Started place/route in exec session59285 using implement_full.tcl,
log full-11-rxdiag-v1-learning-route.log. Its outputs use placed_route*.rpt/dcp;
audit_route.tcl expects route.dcp, so use a documented checkpoint alias/copy only
after route succeeds. Do NOT use resume_full.tcl (historical async clock groups
would override max-delay bounds). Existing synth checkpoint retains5ns CDC bound
and4ns Gray skew. Next: finish route, resource/timing/CDC physical audits, then
FLOOD_ONLY new full build and11-port functional/congestion checks. HW untouched.

Follow-up: learning route59285 completed. Measured31091LUT/41369FF/24BRAM,
0DSP,11GTP,22BUFG,7PLL,6MMCM; budget PASS. Raw WNS+.203ns,WHS+.028ns,TNS/THS0,
no_clock/internal_unconstrained0. BoundaryNSTD/UCIO retained; no board signoff.
Created documented relative aliases route.dcp->placed_route.dcp and route timing/
util reports->placed_route outputs, solely for existing audit tools.
Active safe offline jobs at checkpoint:
- session78812: routed learning CDC/skew/exceptions/methodology/resource audit,
  log full-11-rxdiag-v1-learning-route-audit.log. When complete, classify_cdc.py
  cdc_details.rpt and check_cdc_physical.py the build dir; do not infer PASS.
- session97023: full11physical+CPU FLOOD_ONLY SYNTH-ONLY, input11-rxdiag-v1-flood,
  label11-rxdiag-v1-flood-real,2threads; log full-11-rxdiag-v1-flood-synth.log.
  Check synthesis resource budget before routing; frozen source manifest exists.
- session23591: actual11physical+CPU diagnostic acceptance W16 (same prepared
  compiled TB as passedP2), log diagnostics-system-counters-11.log. No library
  rebuild until finished; do not claim11-port test PASS yet.
Next safe work: collect these results, resolve unexpected CDC/timing findings,
route flood only after gates, and retain exact reports/source hashes. No HW.

Follow-up: learning routed audit78812 completed; classify/physical/resource
checks PASS. MaxGray skew1.040ns,48groups,88raw reviewedCritical retained;
no unexpected exceptions. P11/W16 actual diagnostic test23591 PASS84981ns:
active physical0/1+CPU11 exact counts/admin retention and byte-scored forwarding.
Qualification evidence/rxdiag-qualification.json records learning-only scope.
Flood synth97023 PASS limits31444LUT/39930FF/24BRAM/0DSP. Started:
- session45818 FLOOD route, full-11-rxdiag-v1-flood-route.log.
- session76258 FLOOD synthesis CDC audit, full-11-rxdiag-v1-flood-synth-audit.log.
- session99314 P2/W4 FLOOD diagnostic fixture (now mode-aware and checks unused
  banks when P>2), diagnostics-system-flood-counters-2.log. Existing completed
  P11learning result used previous fixture and does not assert unused bank zeros.
Next safe work: collect these results, full flood routed/physical checks, rerun
P11 with expanded bank checks and sustained/congestion tests. No HW access.

Follow-up: FLOOD route45818 completed; measured28845LUT/39711FF/24BRAM/0DSP,
11GTP/22BUFG/7PLL/6MMCM,resource gate PASS. Raw WNS+.096/WHS+.049ns,TNS/THS0.
Synthesis CDC76258 classified PASS; raw results retained. Source integrity both
modes PASS57live+frozen inputs each. P2FLOOD diagnostic test99314 PASS90021ns.
Active jobs now:
- session20645 FLOOD routed audit,full-11-rxdiag-v1-flood-route-audit.log. After
  completion run classify_cdc.py cdc_details.rpt and check_cdc_physical.py itsdir.
- session28913 expanded P11W16 learning counter test,all inactive banks included,
  diagnostics-system-all-banks-11-learning.log.
- session93700 expanded P11W16 FLOOD counter test,all inactive banks included,
  diagnostics-system-all-banks-11-flood.log.
Do not rebuild shared GHDL library while tests run. Next: collect/qualify these,
then current-source sustained/congestion regressions (compile_traffic.py prepared
library; existing traffic fixtures). RX lifetime diagnostics do not yet cover
TX/bytes/link/FDB; aging/platform/SoC/physical media remain open. No HW access.

Follow-up: flood routed audit20645 complete; classifier/physical/resource PASS.
MaxGray skew.877ns,min slack3.123ns,48groups,47reviewed reset spills; raw88Critical
retained/no unknowns. Expanded P11W16 all-bank diagnostics28913/93700 both PASS
90669ns (all12banks,active expected+inactive zero+admin lifetime retention).
Qualification rxdiag-qualification.json now records both implementations.
Started current-source load regressions after successful compilation:
- session59632: switch_traffic_tb P11W16 BURST_FRAMES256; exact steady permutation
  rates,20frames*10many-to-one overflow conservation,recovery. Log
  rxdiag-learning-11-load.log. This test uses learning mode; do not pass flood flag.
- session15370: flood_overload_tb P11W16 STALL_CPU1; bounded flood queues,CRC/byte
  scoreboards/host backpressure and recovery; log rxdiag-flood-11-overload.log.
Both are safe offline and may be slow. Poll before library rebuild; neither PASS
claimed yet. Next safe work: collect these tests,then remaining TX/byte/link/FDB
lifetime diagnostics and timed aging. Board-safe startup/physical/SoC remain
separate open blockers. No HW or external project changes.

Follow-up: flood CPU-stall load15370 completed PASS95533ns,20=18received+2dropped,
host18 and clean recovery. Learning256 load59632 remains running,not stalled HW:
all11rate checks PASS18816span=18816target,congestion200=18received+182dropped;
final recovery has not yet emitted completion. Do not mark full PASS yet. No
other jobs active. Poll59632 next; no shared library rebuild until it finishes.
Added summarize_rxdiag_tests.py -> rxdiag-test-results.json with strict completion
and bank/rate-phase checks; incomplete logs never become PASS. Acceptance pointers
now reference RXDIAG-v1 current reports instead of historical RXER-v1; historical
qualifier retained explicitly. Remaining diagnostics list corrected to TX/bytes/
FDB/link/reset-interrupted accounting. Reviewed real FDB completion boundary in
DIAGNOSTICS_DESIGN.md (not implemented). Next safe work: finish current recovery
and refresh summary; then source-aligned FDB/lifetime counter extension. HW untouched.

Follow-up: learning load59632 completed PASS491413ns,including final recovery.
11rate spans18816=target18816;200congestion=18received+182dropped; both-mode bank
and load summary now allPASS. No jobs left running at checkpoint. All measured
RXDIAG-v1 source files remain unchanged from frozen implementations.
Next FDB source tap was tested in an isolated renamed upstream mac_lookup copy,
not production RTL: W1/4/16/64 PASS hit1/miss2/special3excluded,aligned sourceport,
held output40cycles without duplicate counts. WRAP8entry/3port scope only;
production replacement-policy/saturation tests still required. Script
 test_fdb_events.py;logs fdb-events-exploration.log;hashes fdb-events-inputs.json.
Next safe step: integrate real FDB adapter/event exports and core-clock lifetime
bank/CSR,capability absent/zero in FLOOD_ONLY. Test configured policy,reset and
back-to-back traffic; then remeasure complete subsystem after RTL changes.
Remaining TX/bytes/link/aging/platform/SoC/HW work stays open. HW untouched.

Follow-up: native FDB adapter/exports integrated through mac_core and switch_core;
production PLRU W1/4/16/64 event test PASS. switch_system now has2x64bit per-source
FDB counters at device5/8word windows. count2 in learning,count0 capability absent
inFLOOD;datazero inFLOOD. RX device4 unchanged. Five primitive groups PASS;full
switch-directed elaboration PASS. Current source is newer than RXDIAG-v1 measured
baseline; README/acceptance flag fresh implementation required,not resourcePASS.
Active whole-switch scored FDB/RX/CSR tests now:
- session46335 P2W4learning, fdb-system-counters-2-learning.log.
- session25431 P2W4FLOOD, fdb-system-counters-2-flood.log.
Poll both before shared library rebuild. Expected learning FDB physical0hit1/
miss2,physical1hit1/miss0,CPUhit1/miss0. FLOOD capability/countzero. Next safe work:
finish these tests,add reset/back-to-back and saturated-policy checks,then new
full11physical+CPU synth/route/resource/CDC for both modes. No HW access.

Follow-up: whole-switch P2W4 FDB counters46335/25431 both PASS90957ns,with learning
hit/miss and flood no-capability zero expectations. Native PLRU expanded test
PASS W1/4/16/64:32back-to-back frames ->32results/newhits;unfinished-query reset
clears old event/table,then A query misses. No jobs left from those tests.
New active jobs:
- session45676 Vivado2025.2 full11physical+CPU learning SYNTH-ONLY FDB-v1,
  label11-fdb-v1-learning-real,input11-fdb-v1-learning,4threads;log
  full-11-fdb-v1-learning-synth.log. Frozen manifest/snapshot created. Check actual
  resource budget after synthesis before route. No FDB-v1 resource/timing PASS.
- session15647 P11W16learning full RX+FDB/all-bank diagnostics,
  fdb-system-counters-11-learning.log.
- session62183 P11W16flood full RX+FDB/all-bank diagnostics,
  fdb-system-counters-11-flood.log.
Poll these before shared library rebuild. Completed test records/source hashes in
fdb-v1-test-results.json/fdb-v1-test-inputs.json. Next safe work: collect results,
synthesis CDC audit/resource gate and route; new flood build/requalification.
Current measured qualifier remains frozen RXDIAG-v1,not FDB-v1. HW untouched.

2026-10-21 user now has Kasli DIOT connected to EKF via USB and threeRJ45SFP/I210
links. Read-only host inventory under canonical EKF lease complete;lease released.
New FTDI0403:6011 USB1-1 factory descriptor/no serial,fourtty interfaces. No FPGA
IDCODE read,program/reset,UART open,I2C write,network change/testTX. AllI210adminUP
but carrier0 is expected before board SFP/PCS startup; do not demand cablemap yet.
Reviewed existing ARTIQ DIOT expander code offline; recorded7-bit addresses,mux,
masked SFP0..2enable/SFP3disable and preserve-other-controls rules in
profiles/kasli_diot_sfp012.json. This is not executed/qualified startup HDL.
Older bringup USBserial00001/config/IP/runtime are not this factory-descriptor
identity; do not load old image or use its adapter selector automatically.
Next safe step: prepare board-safe panel3 startup/top and simulated I2C family/
NACK/reset sequencing,then bounded locked FPGA identity/readiness and volatile
bringup. Existing benchmark top has temporary logical pins and cannot be loaded.
Prior FDB synthesis45676 and P11tests15647/62183 have completed in logs; collect
resource gates/CDC and new qualification offline in parallel with startup work.
No hardware fault inferred and no further user cablemapping answer required.

2026-10-21 continuation: implemented standalone register-transaction SFP startup
prototype outside benchmark RTL.39GHDL cases PASS:4families/mixed,27NACK command
positions,timeout/error/missing response,IOCON/BANK checks,backpressure and reset.
Masked safe-latch-before-direction sequence preserves non-TX bits and enables
onlySFP0..2,SFP3staysdisabled. No physicalI2C engine,top,bitstream or writes yet.
MCPBANK1 explicitly rejected via register05bit7 before writes;GPINTENBbit7 used
inBANK0 also fails closed. Documentation records partial-enable busfault cannot
be rolled back automatically. Next safe work:open-drain transaction executor and
line-level simulation,then board-safe3SFP top. User cablemap is not needed yet.
Other completed results: FDB-v1 P11learning/flood15647/62183 PASS94413ns.
Learning45676 synthesis34967LUT/47167FF/24BRAM/0DSP,clock/GTP gatesPASS.
Started session27959 learning synthesisCDC audit and session47502 learning route,
logs full-11-fdb-v1-learning-synth-audit.log / full-11-fdb-v1-learning-route.log.
Poll them next; frozen FDB-v1 source excludes startup prototype. No FDB route
PASS/floodremeasurement claim. Current host/board state untouched this turn.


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

Active session26628: FDB-v1 FLOOD_ONLY generation, freeze and synthesis-only;
log evidence/full-11-fdb-v1-flood-synth.log. Next collect resource gate, then
synthesis CDC audit and route. Learning route audit33918 completed and recorded.
No hardware acquired or changed in this continuation.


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


2026-10-21 panel3 diagnostic candidate added: gateware/panel_diagnostic.py
and panel_telemetry.py; elaboration PASS. Three BASE-X PCS/GTP endpoints,
OSC2-derived SYS, finite startup reset, independent synchronized link bits,
periodic UART binary snapshots, no fabric/frame generator/I2C writes. UART
waveform tests PASS at3divisors/9packets including mid-packet input changes.
Documentation prototypes/diagnostics/PANEL3.md. Candidate synthesis session11648
running, log evidence/panel3-diagnostic-synth.log; source_manifest.json in
evidence/panel3-diagnostic. No pin/clock/CDC/board qualification yet. Next inspect
synthesis then implement real constraints and local reset/clock qualification.
FLOOD_ONLY route44081 completed; routed audit46825 is finishing methodology.
Synthesis CDC endpoint classification PASS; next run routed classification and
physical checker once audit completes. No HW access in this continuation.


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

Panel3 diagnostic synthesis11648 PASS (not resource-comparable to fullswitch).
Started constrained place/route session4363, log evidence/panel3-diagnostic-route.log,
script scripts/implement_panel_diagnostic.tcl. Exact CAD pin bindings and three
GTPE2_CHANNEL_X1Y0..2, commonX1Y0/refIBUF_X1Y1. Ref125MHz plus independent
RX/TX root constraints, 5ns cross-root maxdelay; no clockgroup falsepaths.
UART register-to-pad bounded8ns; no synchronous receiver requirement assumed.
Next inspect route errors/CDC before any hardware. New script is not included
in the initial panel manifest; must capture expanded frozen candidate before
claiming a qualified build. No bitstream emitted or HW acquired/changed.


2026-10-21 diagnostic continuation: first route4363 FAILED before placement
because Vivado requires explicit -from with set_max_delay -datapath_only for
UART. Failure log retained panel3-diagnostic-route-invalid-uart-constraint.log.
Fixed explicit ref125 source; oldcandidate rerun96555, not currentqualification.
Review found old panel wrapper used upstream PMA without project CDC repairs.
Switched panel candidate to local shared_pma.PMA_A7_GTP_BASEX (native TX clocks),
registered each link in its TX domain before MultiReg to SYS. ElaborationPASS.
Version2 uses separate build/evidence panel3-diagnostic-v2 to preserve provenance.
Frozen all local generator/dependency scripts plus generated Verilog in v2
source_snapshot/source_manifest. Synthesis59849 running; log
evidence/panel3-diagnostic-v2-synth.log. Next inspect results then run updated
implement_panel_diagnostic.tcl (now pointsv2). Oldcandidate route results cannot
qualify currentv2. UART waveform tests previouslyPASS remain applicable to
unchanged telemetry module; clock/reset simulation and routed CDC review pending.
No hardware accessed; no FPGA/clock/reset/flash changes.


2026-10-21 panelv2 synthesis PASS, route33765 FAILED during clockplacement:
PLL/BUFH pair cannot share required clockregion. Originalv1 retry96555 failed
the same rule. No dedicated-route override used. V3 changes native PHY user
clock buffers TX/RX to BUFG, preserving independent RX domains and CDC repairs.
It requires measured BUFG usage/place verification, not an assumed fit.
Extracted unchanged saturating startup counter to panel_startup.py and tested
exact reset release/no-retrigger at widths2/4/8, two freshconfigurations each,
PASS (initial test had off-by-one expectedcycle, corrected to2**bits-1).
No analog PLL/clockloss proof. V3 elaborationPASS; synthesis91358 currently
running, log evidence/panel3-diagnostic-v3-synth.log. Source frozen under
evidence/panel3-diagnostic-v3/source_snapshot and manifest. Next collect synth
and run implement_panel_diagnostic.tcl (nowv3), then inspectclockplacement/CDC.
No HW accessed or state changed. Oldv1/v2 route logs retained as FAIL.

V3 synthesis91358 completed successfully; started V3 route in follow-on
implementation job, log evidence/panel3-diagnostic-v3-route.log. Inspect log
completion/errors rather than reusing completed91358.


2026-10-21 panelV3 route39990 PASS:839LUT/1263FF/0BRAM/3GTP,19BUFG/6PLL/0MMCM.
WNS+2.190ns,WHS+.105ns,TNS/THS0,no_clock0,unconstrained_internal_endpoints0,
missingI/Odelay0. Methodology0findings. CDC36paths:33Info singlebit,3retained
abilitybus warnings,all reviewed in cdc_review.json. No critical CDC finding.
InitialDRC onlyCFGBVS1warning. Existing auditedplatform explicitlysetsVCCO/2.5V
(lines489-490); new finalize_panel_diagnostic.tcl uses those settings and
UNUSEDPIN PULLNONE,overtemp enabled. Finalization/bitstream job9365 running;
log panel3-diagnostic-v3-finalize.log. No HW accessed or programming performed.
Next inspect finalDRC andbitstream completion/hash,record frozen source/script
inputs then prepare locked EKF exactUSB/JTAGID preflight and finite UART/link
observation. Do not use oldserial00001 selector,BoosterJLink or reset cards.
Central coordination currently explicitly allows FTDI only; any eventual SRAM
programming must update scope based on user-authorized switch HW test, with
identity/board-state/restoration plan and same locks, not treating FTDI enable
as proof of readiness. Current FPGA runtime/DNA are still unknown.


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


2026-10-21 userGo after3PCSphysicalPASS: added with_switch option to
panel_diagnostic.py. Panel3-switch-v1 instantiates switch_system P3W4learning,
mask7 (CPU disabled/drained), existing MAC/CRC and CDC adapters, all3PCS RX/TX
connected, links synchronized independently into RX domains and TX registered
links used for TX admission. Same proven panel PHY clock topology.
ElaborationPASS, UART/startup regressionPASS. Directed P3W4diagnostic-system
simulation26807 RUNNING,log evidence/panel3-switch-simulation.log.
Vivadosynthesis38929 RUNNING,log evidence/panel3-switch-v1-synth.log.
ROMinit files copied to synthesisworkingdir beforeprocessing; new Tcl now also
includes explicitcopy forrepeatability. Frozeninputs/source_manifest under
evidence/panel3-switch-v1. Next checksimcompletion andsynthresources; then
constrainactual3porttopusingpanel script plusfullswitchCDCGraybounds (cannot
reuse PHY-only constraints without Gray-skew groups). Need routedCDC review
andtimingbeforeSRAMload. Existing panel3diagnosticV3 staysinFPGA; noHW accessed
inthiscontinuation. Packetperformance/CRC/drop test remainsNOT_RUN onhardware.


2026-10-21 panel3-switch-v1: P3W4diagnostic-system26807 PASS91901ns,
alltestscompleted and strict runnerPASS. Synthesis38929 PASS, resourcegatePASS.
Started routedimplementation22481 withscripts/implement_panel_switch.tcl,
log evidence/panel3-switch-v1-route.log. Includesactualpanelpins and
fullswitchCDCconstraints5ns/4nsGray,CFGBVS VCCO/2.5. No physicalloadyet.
Added finite rawframe harness scripts/panel_frame_test.py, explicit--execute
and inheritedremoteboardleasefdrequired, only3inventoriedI210allowed. Nohost
networkconfigchanges.24cases:3broadcast,3unknown,18learned(size60/512/1514),
exact bytes/copies/egress validation. ScorerfaulttestsPASS;dryrunPASS.
ActualhardwareframecasesNOT_RUN. RequiresCAP_NET_RAW (checkboundedprivilege
without changingmanagement), existinglocalhost+boardleasesandremoteboardlock.
User reports transient cable replug; recheck3carriers beforephysicaltests.
Next collectroute; ensureCPU-disabledoptimization is reflected inCDC review
andphysicalchecker (genericfullswitchcheckerexpectsCPUskewgroups;do not
blindlywaiveunexpectedabsence). AddcoherentUARTcounterslater; currenttelemetry
showslinksonly. NoHWaccess inthiscontinuation; diagnosticV3retained.


2026-10-21 panel3-switch-v1 route22481 finished WNS+.488/WHS+.062, but
CDC audit FAILED:72CDC1/6CDC7 due unsynchronized startupreset reaching MAC
RX/TX logic; do not load V1. Other warnings include expected resetaggregation
and independent linklevel fanout, still require endpoint-specificreview.
Fixed rtl/ethernet_port.vhd: dedicated sync_reset asyncassert/syncrelease
per RX andTX for frameerror/preamble/mactx control. PanelStartup now registers
reset output (avoids combinatorial20bit comparator fanout); startupcounter
regressionPASS forwidths2/4/8 and2freshboots. Changes invalidate applying old
full11 measurementstocurrentRTL; frozen previousresultsremainvalidhistorical.
New panel3-switch-v2 frozeninputmanifest/snapshot; elaboratePASS.
Synthesis15929 RUNNING(log panel3-switch-v2-synth.log). GHDL rebuild+P3W4
regression38553 RUNNING(log panel3-reset-recompile.log then
panel3-reset-system-simulation.log). Do not rebuildsharedlibrary untilcomplete.
Next collectregression+synthesis, rerunimplement_panel_switch.tcl(nowV2),
reviewCDC toverify CDC1/7 gone, then physicalGraybounds andbitgen.
No hardwareaccess thisturn; physicalpanel3PCS diagnosticV3 retained.


2026-10-21 resetfix regression38553 PASS P3W4@91901ns incldiagnosticbanks;
localresetprimitive separatetestsPASS shortgaps/stoppedclock/HOLD_MIN0/7.
V2synthesis15929 PASS resourcegatePASS. Routing42474 RUNNING log
panel3-switch-v2-route.log. Next collecttiming/CDC and verify oldCDC1/7 removed.
Updated physicalchecker respects explicit cpu_enabled=false:3physical-only
optimizedtesttop expects12Graygroups,not16. Existingfrozen11learning/flood
physicalchecker regressionPASS afterchange. CPU remainslogicalinterface but
disabled inmask7andoptimizedinthisboardprototype.
Finiteframeharness now socket-owned PROMISC memberships onlyondedicated3NICs,
needed tocaptureunknownunicast nonlocalMAC, automaticallyreleasedonclose.
ScorerregressionPASS; noactualpacketTXyet. RemoteCAP_NET_RAW/sudo remains
tobechecked underleases; inheritboardlockasfd0if sudo closesfd9; script
checks/proc/self/fd path andflocksameopenfiledescription. No HW accessed.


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


2026-10-21 counter telemetry preparation: PanelCounterPoller added,
SYS-domain WB master for DEV4snapshotbanks0..2 only. Savesoldgeneration,
requests snapshot,waitsvalid/notbusy/newgeneration,checkscount5,reads10words.
Atomically publishes fullbatch onlyaftersuccess; individualbankscoherent but
notglobalsimultaneous. Boundedwatchdog/errors, nopartialpublication.
6mockWB unitcasesPASS inclstalevalid/generationwrap/missingACK/buserror/
badcount/rejection; VerilogelaborationPASS. Notwiredtoactualtop/UART yet,
noresourceclaims. Documentation prototypes/diagnostics/PANEL_COUNTERS.md.
Next implementversionedUARTcounterserializer andrealWBslavesimulation, then
integratepoller resetwithstartup andremeasure newboardtop beforeHW.
NoHWaccess thiscontinuation; panel3-switch-v2 stillretained. Prior576frame
finiteburstPASS,initialpost-loadfirstframelossunresolved.


2026-10-21 version2 countertelemetry implemented:139byte packets KD02,seq,
linkmask,valid/error,3generations,15x64bitRXcounters,XOR. Waveformtests
PASSdivisors4/7 incl atomicpayloadhold,busyrefusal,invalidsuppression and
checksumcorruption. decode_panel_counters.py added; invalidbanks notexposed.
Real VHDLWB/CSR/counter/mailbox regression74571 PASS exact399events plus
stoppedclock/timeouts/errors/reset; this tests slavecontract independently,
not newMigenmaster+realVHDLslave mixedsimulation.
New panel3-switch-v3 generatedwith--switch --counters: pollerandUARTreset
duringstartup,1Hzacquisition,noforwardingdependency. Sourcefrozenmanifest/
snapshotunder evidence/panel3-switch-v3. Synthesis5587 RUNNING(log
panel3-switch-v3-synth.log). Next collectresourcegate,routeusing
implement_panel_counter_switch.tcl, auditCDC/Gray/timing; diagnosticWBcounters
nowlive so oldV2CDCpathcounts/classificationmustnotbeassumed. Frame-path
RTL unchangedfromV2, but allnewimageinputs needrequalification.
NoHWaccess: V2switch remainsinstalledwithKD01linktelemetry,576burstPASS.
Physicalcounterconservation/newmasterrealslaveintegration/startuplossremain
pending. Do notdecodeKD01asKD02.


2026-10-21 panel3switchV3 synthesis5587 androute46233 PASS:7068LUT/12130FF/
5BRAM,WNS+.632/WHS+.034ns,12Graygroups maxskew.906ns,physicalcheckerPASS.
CDCraw has6additional resetfanout endpoints forlive diagnosticmailbox/reset
release. review_panel_switch_cdc.py extendedonlyforuart_version2exact6endpoints
(total18panelstatus/resetfanouts); CDCledgerPASS no unreviewedpaths; rawfindings
retained. ResourcegatePASS. Bitgenfinalization71435 RUNNING log
panel3-switch-v3-finalize.log; nextcollectcompletion/hash andactualHWcaptures.
Mixedsimulationfirst29575failedbecauseephemeralVivadoruntime lacked/usr/bin/gcc.
Rerun48479 installedbuild-essential onlyinonedisposablecontainer (notsharedimage),
xsimPASS15626ns: actualMigenmaster generatedtimeout1000 +actualVHDLWB/CSR/
mailbox3banks conserveall15counters,stoppedsource timeout/nopartialpublication.
Productiontimeout1250000; source/summary panel-poller-mixed-result.json.
Boundedcapture_panel_counters.py added,inheritedboardleaserequired,UART2readonly,
3..30sec,restorestermios. KD02streamdecoder resyncunitPASS6chunksizeswith
corruption/oldversion/partialheaders. Capturechecksvalidstatus,checksum,seq,
generationadvance. NextdeployKD02scripts+bitstream underallleases andcapture
baseline/traffic/after; accountbackgroundtraffic beforeexactconservationclaims.
NoHWaccess thiscontinuation; retainedKD01V2 switchunchanged.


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
