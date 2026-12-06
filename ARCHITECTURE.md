# Architecture

Prototype-v0.1-development uses the existing SatCat5 store-and-forward dataplane
and LiteEth Artix-7 1000BASE-X PCS/GTP. The Stage0 comparison was completed before
adding the local mode/control adaptations. No IPv4 router,White Rabbit endpoint,
PTP,SoftPLL,operating system or running RISC-V is required for forwarding.

## Boundaries

| Boundary | Implementation/status |
|---|---|
| switch_core | SatCat5 arbitration,packet checks,FDB and per-port packet queues;local adaptations documented below |
| ethernet_port | Existing preamble RX/TX around raw LiteEth PCS bytes;FCS retained until store-and-forward validation |
| cpu_port | Existing port_stream:8-bit READY/VALID/LAST;host omits preamble/FCS;hardware pads/appends/strips FCS |
| register_interface | Wishbone Classic to ConfigBus;single commands,read timeout and ACK/ERR turnaround |
| platform_adapter | Partial generator/Tcl mapping only;board clock/SFP/I2C/reset startup and safe host boundary integration remain open |

rtl/switch_system.vhd connects P physical ports and one logical CPU port.
Defaults:125MHz shared core,64-entry FDB,2KiB ingress/4KiB egress per port,
16 packet descriptors,PTP/VLAN/PAUSE/priority queues disabled,precommit disabled.
All incoming CRC decisions precede packet commit; cut-through is not selected.
CRC/length failures and overflowing packets are discarded before commitment.
No extra full LiteEth MAC or IP stack is instantiated around the PCS.

External physical datapaths are8-bit125MHz. Shared widths are4bytes for2 ports,
8bytes for4,and16bytes for8/11/12. The128-bit125MHz core offers16Gb/s raw service;
metadata/arbitration overhead is separately tested. Minimum-frame independent
pairs are exercised at84-cycle wire spacing; finite bursts are not an unlimited
all-pattern throughput qualification. An8-bit shared bus cannot carry twelve
saturated links;32-bit125MHz is appropriate only to smaller configurations.

## Clocks and reset

Each recovered RX clock stays independent. A QPLL common is shared within each
quad;lane reset requests are ORed once rather than multiply driven. Optional
shared TX clocks provide125/62.5MHz from a quad's common reference. TX elastic
buffers retain phase tolerance. Sharing across unrelated nominal125MHz sources
is not allowed. --common-diot-ref shares the two DIOT quads only because their
references come from the same Si53312 fanout. The panel reference stays separate.

The first twelve-port all-regional-RX arrangement failed MMCM/BUFH placement.
The hybrid arrangement uses regional clocking for two lanes per quad and global
clocking for the other two. Actual clock counts and placement results are in
RESOURCE_COMPARISON.md and TIMING_REPORT.md. No CLOCK_DEDICATED_ROUTE override is
used. Clock-domain FIFOs/synchronizers remain; timing clock groups do not replace
CDC review. Platform startup must eventually establish the actual clock sources
without firmware assistance.

Hardware reset establishes forwarding defaults. Device3/register0 controls a
physical+CPU administrative mask,with a compile-time DEFAULT_PORT_MASK override.
Mask bits cross into each port domain through synchronizers. The shared pipeline
queues a mask snapshot per packet,so configuration changes do not split a frame's
destination decision. Ingress is disabled and the affected TX queue resets when
a port is disabled/down. Select a loop-free startup topology;there is no STP.
Disable unwanted paths before enabling replacements. No CPU action is needed to
maintain a previously configured forwarding topology.

## FLOOD_ONLY

FLOOD_ONLY removes MAC lookup and learning hardware during elaboration. A small
packet-mask FIFO excludes ingress;the same CRC checks,arbitration,BRAM queues,
active-port masks and overload behavior remain. The capability register reports
zero FDB entries. Valid MAC-control destinations are accepted in this mode.
It is a flooding bridge,not a physical Ethernet hub.

Every input may request all other outputs,so multiple saturated inputs oversubscribe
those outputs. FLOOD_ONLY cannot provide lossless independent full-rate pairs
for N>2. Bounded drops under that load are expected. Tests verify concurrency,
CRC rejection,queue/drop conservation,and continued operation of other outputs
when a physical output or host stops accepting data. Learning remains preferable
if its complete implementation meets the target;measured FDB savings are modest.

## Source adaptations

Original notices/licences are retained. scripts/make_satcat5_adapters.py recreates
all changes from pinned upstream, including focused FIFO/reset adapters;adapters/satcat5 contains complete copies and
reviewable diffs. Adaptations cover the old XSim clock delta workaround,mask/flood
mode,MAC-control acceptance,statistics error routing/snapshot domain,duplicate-key
TCAM payload update,and correct tagging of internal confirmation reads. Separate
before/after tests reproduce the functional defects. LiteEth PCS remains unchanged;
gateware/shared_pma.patch records clock-sharing and comma-control CDC changes
to its PMA wrapper; local LiteX clock-reset sampling annotations are BSD-licensed.

The1Hz scrub request is **not FDB aging**. Timed aging,dedicated CRC/FDB/link-event
counters and complete platform integration remain open. Resource reports include
only implemented functionality. No power consumption has been measured.

## Selected deployment

The accepted build uses P=11: DIOT1..8 and SFP0..2, plus the internal CPU stream.
SFP3 is excluded. Twelve-physical-port runs are retained as scaling/comparison
evidence. The logical CPU port consumes no transceiver.

The current generator explicitly buffers sys with a BUFG and connects both PHY
system logic and switch_system.clk to its output. `11-global-*` builds qualify
this connection; earlier `verified` and `sysbufg` attempts are historical.
The checker rejects raw-clock bypasses. This is independent of recovered RX
clocking and does not replace CDC signoff.

## CDC repair boundary

Descriptor FIFOs use extended registered Gray pointers, cell-level synchronizer
properties and explicit delay/skew constraints. Packet FIFO watchdog reset uses
its own output clock domain. Reset asserts asynchronously and releases through
local shift chains, including after a stopped RX clock. Statistics RX/TX bundles
use a closed-loop held-data mailbox into sys; fast refreshes coalesce and there
is no all-port atomic snapshot guarantee. PCS alignment and link/error levels
are registered/synchronized at their actual source/destination boundaries.
The raw reports, endpoint classifications and stopped-clock tests are described
in [CDC_REVIEW.md](CDC_REVIEW.md). No asynchronous clock group masks the new5ns
datapath and4ns Gray-skew checks.

```mermaid
flowchart LR
  RX["Per-port recovered RX clock"] --> IN["Packet RAM + committed descriptor FIFO"]
  IN --> CORE["Shared switch core: sys125MHz"]
  CORE --> OUT["Per-output packet FIFO"]
  OUT --> TX["Physical TX clock"]
  CPU["CPU stream: sys domain"] <--> CORE
  RX --> RS["RX snapshot mailbox"]
  TX --> TS["TX snapshot mailbox"]
  RS --> CSR["CSR/statistics: sys domain"]
  TS --> CSR
```

Identical nominal125MHz frequencies do not establish a phase relationship.
Recovered RX, reference-derived TX and sys are treated as distinct clock trees.
Only clocks derived from the same primary tree retain their synchronous timing
relationship. Reset release is local to every destination, not distributed as
an unsynchronized deassertion from sys.

## PHY frame-error integrity

The RXER-v1 revision keeps a frame-scoped abort separate from diagnostic rxerr.
It includes errors in preamble/SFD, data/FCS and the first termination cycle,
passes the abort in the same RX clock domain, and gates the frame checker via
the existing CRC engine's matched error sideband. Valid-FCS PHY-error frames are
reverted before shared forwarding/FDB learning. The logical CPU interface and
its error handling are unchanged. See RX_ERROR_REVIEW.md for failure reproduction,
minimum-IFG recovery, reset and exact source qualification.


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

## FDB policy revision — 2026-10-23

Production switch_core explicitly selects SatCat5 TCAM_REPL_WRAP:64-entry cyclic
insertion replacement, shared by all ports. Existing-key updates change its port
payload without consuming an insertion slot; they do not refresh insertion order.
At capacity new keys evict oldest insertion order. This avoids the observed PLRU
stale-slot freeze across queued learning writes (two distinct keys wrote slot0).
It is a replacement policy, not a timer-based MAC-aging implementation.

Four mixed-frame/phase/ingress-buffer candidate cases and full64-entry
fill/update/eviction regressions pass. The latter also passes original Xilinx
UNISIM small RAM. Production architecture body exactly matches the tested
candidate except its name. Existing bitstream/resource/timing results describe
older PLRU revisions; new-policy synthesis/implementation and hardware validation
remain pending. No claimed resource reduction or physical FIFO-drop fix.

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
