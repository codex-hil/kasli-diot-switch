# Concurrent AF_XDP candidate

Offline protocol model only; no concurrent AF_XDP hardware qualification.
Existing finite single-stream results and earlier PACKET_MMAP results stay separate.

First target: duplex on enp23/enp21, then a three-port directed cycle. Each NIC has
one RX owner and each source a unique destination. No management NIC, congestion
fan-in or multiple XSK owners per NIC. Start with1000frames/request1000pps per source,
then existing10k/50k/80k steps only after each prior case passes.

One coordinator must multiplex all native RX process outputs. Do not start several
run_afxdp_single.py instances: they would race on UART and global pktgen. Do not block
one receiver's readiness callback waiting for another callback on the same loop.

Protocol:

1. Hold all three leases; verify current identities/cabling/mapping and empty XDP/
   absent pktgen. Save static policy/profile hashes once for the group.
2. Launch all owned native RX processes with private teardown pipes and identity-
   specific sequence expectations. Drain all output continuously. Validate all
   readiness markers and actual RX deadlines, no forced readiness.
3. One fresh shared PCS/FPGA baseline plus all attached NIC reads. Recheck every
   receiver alive and minimum4seconds actual receive margin after the last read.
4. Launch exactly one owned pktgen group in duplex/cycle mode, configured distinct
   source CPUs when available. Validate every generator result independently.
5. Keep every RX attached until all report FINISHED_ATTACHED. One final FPGA capture
   plus all NIC reads; complete before earliest receiver's10second ACK deadline.
6. Only after valid final capture send each private ACK. Validate all raw sequences,
   descriptor errors, per-NIC deltas, mapped aggregate ingress and static policy.
7. Independently confirm all owned XDP programs removed, group pktgen removed and
   PCS ready before releasing leases. On failure/cancel, abort the entire group,
   terminate only owned processes and inspect each NIC; unknown cleanup retains leases.

The pure Barrier model enforces topology, phase ordering, monotonic times, receive
margin, collective final capture, ACK timeout and all-member cleanup. Tests cover
successful duplex/cycle,14fault scenarios, bad topology and clock regression.
It does not execute process I/O, validate real BPF ownership or prove actual timing.
Next implement shared snapshot acquisition and failure tests, then bounded process
orchestration before hardware. Do not present the model as a functioning executor.

Long-duration80kpps needs separate design: current sequence limit100000 permits
only1.25seconds per stream. Repeated rounds are repeated finite trials, not sustained
traffic. A sustained mode needs bounded-memory continuous sequence validation and
longer watchdog/snapshot/ACK design; do not increase the bitmap limit silently.


## Shared snapshot implementation — offline

snapshot_group performs exactly one fresh FPGA capture followed by all selected
NIC reads. It checks every receiver attached before/after each command, bounded
remaining deadline, monotonic clock and cancellation, validates telemetry/bank
schema and essential NIC statistics, and retains partial JSON on failure.
It refuses reused capture files or duplicate/foreign NICs. Reads are sequential,
not atomic. No ACK or generator action is performed by acquisition.

acquire_phase connects this result to Barrier. Baseline requires all READY before
any UART read and uses minimumRXdeadline−4s. Final requires all FINISHED, uses
earliestfinish+9s (one-second ACK reserve), then enters ACK state without sending
anything. Exceptions abort the group. Generator start and ACK writes remain the
future event-loop executor's explicit responsibility.

Three snapshot test groups cover duplex/cycle and10failure cases; two phase groups
cover successful ordering/noACK and6refusals. Three previous barrier groups pass.
All device tools and clocks are mocked; no hardware acquisition or process
orchestration is qualified. Next central nonblocking native process/event loop,
private per-receiver pipes, owned cleanup and single pktgen lifecycle with tests.


## Native process transport (host-only tested)

Receivers owns each spawned process group, continuously multiplexes nonblocking
stdout, bounds retained output1MiB per receiver and parses ownership/deadline/
ready/finish markers with duplicate/order rejection. Each child inherits only its
private ACK read pipe plus the caller's lease on stdin. ACK is available only after
collective Barrier final admission. Closing pipes/TERM/KILL affects only process
IDs created by this object; caller must always close in finally after partial
launch failure. Ownership/output/error evidence remains for independent BPF cleanup.
Process exit alone is not proof that XDP/UMEM/device cleanup succeeded.

watch_group_command starts one owned bounded command while continuing to drain
all RX output and cancels that command on receiver death/protocol error/cancel.
It also rechecks group state after command completion. This can support both one
pktgen group and shared captures without separate UART workers.

Five transport test groups use real short-lived Python subprocesses/private pipes:
two/three-member ACK, malformed/duplicate markers, receiver death/partial launch,
TERM→KILL escalation, command success/cancel/death. Two phase regression groups
also PASS. No network/BPF/hardware actions. The tested fixture commands are not
native-probe hardware tests. A complete executor still needs pinned native command
assembly, all-member identity/BPF preflight and guarded independent cleanup,
actual generator-result validation and group RX/counter verdict wiring.


## Group lifecycle composition — offline

execute_group composes preflight, all native starts/ownership markers, shared
baseline, exactly one generator group, all finishes, shared final, private ACKs,
raw per-receiver sequence/counter review and independent cleanup. It requires
independent unique bank mappings for every source; current retained bank2 evidence
alone is insufficient for physical duplex. Final receiver exit may be staggered.
The generator reviewer validates every source result and complete pair/count/size/
rate/mode metadata; missing/foreign/error results reject.

Cleanup runs on partial launch, timeout/cancel, snapshots, generator or RX failures.
An owned leftover may be atomically detached only if current ifindex/schema and
all nonzero XDP IDs match that receiver's recorded owner; foreign programs are
never detached. Empty-XDP, freshPCS, staticpolicy and pktgenabsence are independent
callbacks. Unknown cleanup yields FAIL_GROUP_CLEANUP_RETAIN_LEASES, not PASS.

Four composition groups pass: synthetic duplex success,18failure paths, owned
leftover recovery, and duplex/cycle generator validation (8negative variants).
Real host transport5groups and sharedphase2groups regressions PASS. Injected tools/
clock/process fixture make composition deterministic; no concurrent hardware run.
The engine has no live CLI/adapter yet. Next pinned-command/read-only identity/
staticpolicy/sharedPCS/watch/BPF-cleanup adapter and adapter failure tests, plus
independent reverse-source bank provenance before first1000frame duplex attempt.


## Live sanity adapter prepared — not hardware-run

run_afxdp_duplex.py now supplies pinned native commands, read-only static/NM/
profile capture, schema-checked XDP inspect, one shared PCS admission, monitored
snapshot/generator commands and guarded native cleanup. Explicit --execute, root,
exact inherited remote lease, native SHA256, fresh output directory and passing
--reverse-proof-directory are required. Only fixed duplex sanity1000frames60B/
1000pps per source is enabled. The dry-run path does no device access.

Historical enp21→bank0 mapping was independently replayed from two earlier single-
source raw captures (10k and100kframes), with exactbank0-only deltas. This does not
establish unchanged present cabling/image: a new reverse single-source sanity
trial must pass before duplex. Proof verifier replays raw generator source/tuple,
RXsequence/counterbank0, static/cleanup status and matching native-probe hash from
its parent manifest. Synthetic reverse proof fixtures exercise acceptance and six
rejects; they are explicitly not physical mapping proof.

Adapter2groups/8faults, composition4groups and reverseproof2groups/6rejects PASS;
all device operations mocked. New live adapter NOT_RUN. Next underall3leases:
confirm identities/cabling, deploy pinned sources, single enp21→enp23 sanity with
sourcebank0; only upon raw review/static/cleanup PASS start fixed duplex sanity
using that proof in the same bounded session. Stop on any failure, independently
inspect/clean owned XDP, pktgen and static policy before release; unknown cleanup
requires retaining leases. No NM/FPGA/profile changes authorized by the adapter.


## First hardware attempt

Current reverse-source sanity proof PASS underall3leases, then duplex baseline
rejected: linkmasks2/2/2,valid/error0, no generator orACK. FinalXDP/PCS/staticpolicy/
pktgenchecksPASS,leasesreleased. Both involvedlinks settling after concurrent
XDPbind is consistent with this window, not a proven root cause. FirstFAILretained.
Next offline bounded fresh baseline readiness windows within15sRX/4smargin;
no timing extension/forced mask or suppression of invalidtelemetry. Hardware
concurrent forwarding remainsNOT_RUN. See evidence/afxdp-duplex-v1-hardware-2026-10-22.


## Bounded group readiness controls

Baseline may acquire at most three fresh3s windows, each retained separately.
Only valid complete telemetry with links not yet7 is eligible for another window;
error flags, gaps, malformed counter schema, impossible masks and tool failures
abort immediately. Original records are validated without rewriting link masks.
All windows and NIC reads must finish before minRXdeadline−4s; before any window,
more than3s must remain. No receive timeout extension. Final capture never retries.
Selected baseline/final snapshots are retained in the executor result.

Three new readiness test groups PASS: second/third readiness, caps/deadline/error/
final-no-retry, original2/2/2failure replay without mutation plus4invalid variants.
Snapshot/phase/executor regressions PASS. Candidate not yet retried physically.


## Physical sanity duplex PASS

Freshreverseproof PASS,then1000unique60Bframes/request1000pps each direction,
enp23↔21. Hostgeneratoroverlap998025us,foreignRX0/3,sharedFPGA1015/0/1006,
zero newFPGA/NICerrors. Baselinereadywindow2;sharedfinal/ACK/nativeexits/static/
profile/cleanupPASS;leasesreleased,noNM/FPGAwrites. Rawtiming/margins/sequence/
sourcehashreviewPASS. FirstFAILretained. Finite low-rate duplex only;next10k
profiles/controls offline. Evidence/afxdp-duplex-v2-hardware-2026-10-22/summary.json.


## Three-size duplex10k hardware PASS

Exact admittedsanity/min-mid-max10k tuples now forwarded throughnative/generator,
higherprofilesstillreject. ControlsPASSbeforeall3leases. FreshreverseproofPASS;
threecases60/512/1514B10000frames/request10000pps perdirection all60000unique.
ForeignRX4/8,3/4,0/1;FPGA10008/6/10005,10002/23/10003,10003/3/10003,errors0.
Hostgeneratoroverlap999791/999813/999798us;readinesswindow3/3/2. Sharedsnapshots/
ACK/margins/static/profile/cleanupPASS. NoNM/FPGAwrites,leasesreleased. Source/
binary/rawreplayPASS;finite duplexscope only. Nextoffline50k controls.
Evidence/afxdp-duplex-10k-hardware-2026-10-22/summary.json.


## Three-size duplex50k hardware PASS

Admitted exact sanity/10k/50k tuples,7forwardcases/mismatch/80krefusals controls
PASS. All3leases freshreverseproofPASS,duplex60/512/1514B50000frames/request50000pps
perdirection:300000unique. ForeignRX0/2,0/0,0/0;FPGA50015/0/50016,50002/0/50002,
50001/0/50001,errors0. Hostoverlap999125/999961/999484us,baselinewindow2/2/3;
sharedfinal/margins/ACK/static/profile/cleanupPASS,leasesreleased. NoNM/FPGAwrites.
Raw/sourcebinaryhashreplayPASS,finiteconcurrentonly. Nextoffline80kcontrols.
Evidence/afxdp-duplex-50k-hardware-2026-10-22/summary.json.


## Three-size duplex80k hardware PASS

All10exactprofileforward/mismatch/unboundedrefusal controlsPASS. All3leasesfresh
reverseproofPASS;60/512/1514B80000/request80000pps perdirection,480000unique.
Foreign0/4,0/1,0/1;FPGA80009/0/80007,80001/0/80001,80004/0/80002,errors0.
Hostoverlap999996/999995/1000097us,baseline3/3/2;allmargins/ACK/static/profile/
cleanupPASS,leasesreleased,noNM/FPGAwrites. Largeframehostestimates984.039/
984.226Mb/s per direction withoverhead,notcalibratedwiremeasurements. Finite~1s,
not sustained/full11/SoCproof. Nextoffline3-portcycle/soakcontrols.
Evidence/afxdp-duplex-80k-hardware-2026-10-22/summary.json.


## Three-port cycle first attempt

Sanity-onlyCycleOps/CLI prepared, shares identity/static/snapshot/generator/
cleanup operations with duplex; native/gen pairs23→21→25→23, independent banks
2/0/1. Third-sourcebank1 and reversebank0 single1000frameproofs physicallyPASS
beforecycle underall3leases. FirstcyclebaselinePASS but2sgeneratorwatchdogFAIL.
Three1000frame/errors0 generatorrecords do not override timeout; no valid final
snapshot/ACK/RXverdict. All3XDP/PCS/static/profile/pktgencleanupPASS,leasesreleased.
NoNM/FPGAwrites. OriginalFAILretained. Nextoffline generatorwatchdog budget review
within existing3sgeneration+1sdrain allowance andtimeoutcontrols beforeHWretry.
Evidence/afxdp-cycle-v1-hardware-2026-10-22/summary.json.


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
