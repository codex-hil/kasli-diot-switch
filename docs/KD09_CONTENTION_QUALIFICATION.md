# KD09 sustained two-to-one contention — staged 2026-10-31

User authorized the proposed overload/recovery stage with “Go”. The completed
finite-size/cyclic qualification remains unchanged. No new physical attempt has
been made in this stage.

Candidate: enp23s0 (FPGA bank2) and enp25s0 (bank1) to enp21s0 (bank0), 100,000
1514-byte frames per source at requested 80,000 frames/s each. Nominal offered
duration is 1.25s per source; observed generator overlap must be at least 1.125s.
Require both source sequence streams to make progress, zero integrity errors,
source ingress at least 100,000 each, background at most16, drops only at output0,
and missing sequences bounded by its coherent lifetime64 overflow increment.
No new PHY/CRC/link/reset/inactive events or NIC drops may be excused by congestion.
This is host pacing evidence, not calibrated independent wire timing or fairness.

The new pure contract checks normalized counts, durations, overlap, conservation
and two source-mapped byte-exact60B recovery probes. It cannot admit hardware by
itself. Full lifecycle replay must establish generator normalization against raw
kernel text, fresh UART CRC/schema/counter generations, native owner and private
ACK/EOF/returncode, post-pressure recovery timing with unchanged attachment,
recovery-only counter interval, complete cleanup and V2 configuration restoration.
Recovery frames are outside the pressure accounting interval. Calibration and
source proofs precede that interval as in previous qualified fixtures.

Existing `afxdp_rx_two_source` accepts only100frames/source; existing fan-in
Python contracts and generator checks also pin100. They are not suitable for this
candidate. They remain unchanged, and the existing binary must never be passed
larger counts through a wrapper or relabelled as sustained evidence.

Next: implement a separate explicit native sustained tuple and corresponding
transcript/generator/deadline path with rejection controls; build on Dell using
shared build lock. Then integrate the existing V2 quiescence/restoration fixture,
qualify coupled success and cleanup failures offline, freeze exact sources/native
hashes, and perform one bounded hardware attempt under all existing local and
remote EKF/DIOT locks after fresh identity/ownership checks. No FPGA programming,
reset, persistent write, RSS tuning or unrelated interface changes are planned.
Do not retry a failed hardware version until a distinct diagnosed correction.

Evidence: `evidence/kd09-contention-contract-v1-2026-10-31/`. Synthetic contract
checks passed (5 tests, including18 negative mutations); legacy finite fan-in
contract controls passed. These are software checks, not physical qualification.

## Separate native candidate checkpoint

The separate `afxdp_rx_contention.c` entry now accepts only the explicit
`--execute-contention-v1` command with100000/100000 frames,1514B,20s RX,
queue1or2, the fixed source order and destination, and private ACK. It reuses
identity/ownership/descriptor/cleanup code. The ordinary executable still uses
its original100/100 parser. Existing frozen native binaries were not replaced.
The source selection uses compile-time defaults; it does not add a runtime
large-count option to the legacy executable.

Small local C builds used the existing fastpath sysroot (no heavy FPGA build).
The standalone candidate contract/scorer checked200k interleaved sequences,
13invalid tuples, missing private ACK, legacy rejection and duplicate detection.
First strict test compilation rejected an unused helper; the test was corrected
to assert progress explicitly, and strict compilation passed. Full candidate
compiled without warnings. Its inherited `--self-test` checks original shared
socket-independent helpers; candidate tuple/scorer tests are recorded separately.
Neither test executes sockets/BPF. No hardware execution or lease was performed.

Separate100k transcript checks retain private ACK ordering, owner/ifindex,
sequence/progress/aggregate/native errors/EOF controls and add exact native byte
count with zero foreign frames. Legacy default remains100 and rejects100k output.
Twelve Python tests passed across the new pure contract and transcript, plus
legacy transcript controls. Evidence: `evidence/kd09-contention-native-v1-2026-10-31/`.
Next: raw two-source kernel generator normalization, closed generator entry and
actual deadline orchestration; then V2 fixture/recovery coupled tests and freeze.
The compiled candidate is not hardware-admitted.

## Generator and deadline checkpoint

Added explicit pktgen profile `kd09-contention-2x100k-1514b-80k-v1` to the
existing leased generator. Generic fan-in still refuses unprofiled100k traffic;
old100-frame profiles remain unchanged. A pure reviewer requires exact source
paths, two distinct generator CPUs, status/owned module cleanup,100k/1514B/80k
records, zero kernel errors, unambiguous busy+idle elapsed result and start/stop
interval agreement within2us, >=1.1875s offered duration, <=3.25s whole command,
and >=1.125s observed two-source overlap. This is kernel evidence, not wire pacing.

Pure deadline admission keeps20s RX/10s native ACK/9s software guard. Generator
requires3.25s plus1s drain and.3s reserve before RX deadline. Post-FINISHED
reservation is3.9s pressure capture +.75s probes +3.9s recovery capture +.3s ACK
reserve =8.85s, leaving only150ms initial delay under the9s guard. A late phase
must fail, never extend native deadlines or waive ownership checks. The live
integration must measure/enforce actual commands inside these shared budgets;
these analytic checks do not prove OS/USB/UART timing feasibility.

22 Python tests passed for contract/transcript/generator/deadlines; old finite
fan-in controls and new CLI dry-run passed. No hardware access. Evidence:
`evidence/kd09-contention-generator-v1-2026-10-31/`. Next is bounded owned-process
executor/backend composition, V2 fixture/recovery interval integration and coupled
success/cancellation/deadline tests, then frozen independent replay before HW.

## Coupled lifecycle and V2 fixture checkpoint

Added an injected executor for preflight/start-intent, baseline/raw admission,
owner-bound generation, actual FINISHED, pressure snapshot, positive output0
congestion, attached recovery probe, recovery-only snapshot/validation, private
ACK and full native sequence accounting. Every phase uses actual clocks; owner
inspection time consumes the budget too. A slow ownership check after FINISHED
is a negative control. Cleanup covers partial start and is owned-only by backend
contract. Unknown cleanup retains leases; result persistence failure raises
CleanupUnknown. No live device adapter is supplied by this pure executor.

The separate V2 transaction now couples the lifecycle receipt to200k offered
frames and2000calibration+2000proof frames (1000 per source). It requires a known
child cleanup flag and complete accounting receipt, keeps12reverse undo actions,
two fresh restoration observations and configuration-only semantics. Unknown
child cleanup still retains leases after successful configuration restoration.

32 tests passed, including real pure components and actual V2 journal with
synthetic device callbacks. Controls cover partial start, foreign owner, cancel,
late generator/FINISHED/ownership/captures/probes, invalid recovery, errors after
ACK, missing cleanup, disk failure, no-quiet/no-load and restoration failures.
These are not actual child-pipe, UART or hardware proofs. Evidence:
`evidence/kd09-contention-lifecycle-v1-2026-10-31/`.
Next: actual owned native process/leased station adapter with strict raw recovery
and source-proof validation, coupled child-pipe controls and independent replay,
then versioned freeze and one hardware attempt. No new hardware operation yet.

## Actual child transport and raw replay checkpoint

Added actual OwnedProcess transport for one isolated100k/source receiver:
readiness/actual deadline/FINISHED/private ACK, four ordered result rows,
EOF/no trailing bytes/no stderr, zero return code and bounded owned-child cleanup.
The caller still must pin command/binary and hold shared leases; the transport
contains no NIC discovery or privileged attachment commands. Real child/pipe
checks use Python-generated synthetic stdout with no sockets/BPF.

Raw observation validator replays complete KD09 captures and rejects transitions
in any complete capture window or the pressure/recovery interval. It checks RX
freshness/error conservation, coherent lifetime64 output drops and TX progress.
Recovery requires exactly RX[0,1,1] with no additional drops. Three-NIC validator
requires fixed ifindices/one destination owner, ordered samples and no new
error/drop/reset counters. Probe bytes/times and original native deadline remain
separate mandatory backend/reviewer checks.

Historical2026-10-26 physical recovery raw captures replayed successfully under
the new recovery-only validator; CRC/stale/reversed interval negatives rejected.
This is parser qualification against an old archive, not new100k contention
hardware evidence. Next: leased station adapter and source-proof/recovery timing
bindings, independent whole-trial reviewer and frozen deployment. No new HW.

## Leased station/backend composition checkpoint

Added StationIO subclass for absolute3.9s capture budget shared by all owner
inspections,3s UART capture and three NIC counter queries. Exactly one destination
XDP owner, source interfaces empty, pinned ifindices and inherited collector
lease checks are required. Full capture is retained for independent replay.

Backend pins candidate SHAa0fd14400c147354279d4873f364017ce69ebde453eee43cae10999c2b9643ed,
replays two fresh source proofs with same queue1or2, pins proof file hashes and
original summary timestamps, rechecks before start/generation, journals exact
start intent, uses actual owned child transport and closed generator, and binds
recovery probe timing between complete pressure/recovery captures. Raw recovery
and all NIC counters must validate before private ACK. Preload settling is at
most4whole windows, only LinkNotReady can consume another attempt, and full
capture+generation/drain must still fit the unchanged20s window. No traffic retry.

Station command tests and executor/backend composition tests are synthetic:
raw/proof/native/socket callbacks are patched there and are independently tested
elsewhere; they do not prove physical scheduling. Native hash mismatch refuses
before attach. Source-proof hash mutation and split queues refuse. No new HW.
Next: independent whole-trial reviewer and live stage/V2 runner freeze, review
identity/lease/restoration bindings before one physical attempt. Current modules
alone do not constitute hardware admission.

## Stage/runner and trial replay implementation checkpoint

Added separate two-source calibration/proof stage and V2 root runner using the
same root/host/USB/NIC/canonicalFD0/SSH peer collector, pinned prior long800k raw
archive prerequisite and final cleanup gates. Calibration/proofs are2000frames
each total; no RSS tuning. Runner dry-run exits before device access. These source
modules have not been frozen/deployed and are not hardware-admitted yet.

Backend saves use durable journal writes. Actual generator start/end, every
owner inspection and native transcript/returncode/ACK time are retained. Added
independent stored trial replay for whole baseline attempts, CRC/counter/NIC
intervals, actual generator timing, native sequences and recovery timing/bytes.
It explicitly returns trial-only scope: complete source-proof/calibration,
command/EOF/ownership receipts, quiet window, V2 restoration, manifest and lease
release still require whole-archive review. Replay positive/negative fixture
qualification remains pending; byte compilation is not acceptance of the reviewer.

Existing46contention tests still pass; new runner dry-run passes. No hardware
access, no shared leases acquired and no FPGA/image changes. Next safe work:
qualify independent replay using complete synthetic archives plus mutations,
qualify stage/runner/deployment bindings, freeze exact closure and prerequisites,
then one leased hardware attempt only after those gates pass.
Evidence: `evidence/kd09-contention-stage-v1-2026-10-31/`.

## Trial reviewer qualification checkpoint

Built an explicitly synthetic complete trial archive with serialized KD09 bytes,
valid checksum/generations/cause conservation, two native sequence streams,
generator kernel records, attached NIC counters and probe timing. Independent
trial replay accepts it and rejects10mutations: early ACK, nonzero native exit,
trailing result, wrong generator count, forged accounting, early probe, missing
probe receipt, NIC errors, raw corruption and changed baseline attempt history.
This synthetic positive is not hardware evidence or a whole-archive PASS.

Found and corrected an integration limit: when pressure capture/probes finish
early, the next absolute phase deadline may be more than3.9s away. StationIO now
caps each capture to min(phase deadline, actual start+3.9s), rather than rejecting
unused reserve or extending capture duration. A regression checks this cap;
original20s/10s/9s budgets remain unchanged.

Next: whole reviewer bindings for proof/calibration/owner command/EOF/quiet/
restoration/lease evidence and stage/runner/freezer qualification. No new physical
attempt, lease or image change. Evidence:
`evidence/kd09-contention-replay-v1-2026-10-31/`.

## Whole archive audit checkpoint

Whole reviewer joins exact complete result-file hash manifest, two ordered
unchanged configuration baselines, reverse12-action rollback/two fresh V2
restoration observations, quiet20s raw/passive window, independent trial replay,
two archived source proof/calibration replays, final3NIC XDP/UP/promisc checks,
no remaining child/pktgen and mandatory lease-release receipt. Native transcript
now records observed EOF; trial replay requires it and an ordered owner history
including the final pre-ACK inspection. A failure cannot become PASS through the
executor's own status alone. Whole-review guards remain active with Python-O.

Synthetic whole fixture combines historical source/calibration and V2 fixture
archives with explicitly generated contention traffic records. Its status is
PASS_SYNTHETIC_CONTENTION_ARCHIVE_REPLAY, never physicalPASS. Missing evidence,
forged owner and false restoration verification reject, including when the raw
manifest is recomputed after mutation. These tests do not certify live scheduling
or the newly prepared stage/runner itself. Evidence:
`evidence/kd09-contention-whole-audit-v1-2026-10-31/`.

Next: qualify stage/runner/freezer exact bindings and freeze all source/native/
prerequisite files; then one leased hardware attempt. No HW this checkpoint.

## Frozen one-attempt deployment

Frozen `evidence/kd09-contention-deployment-v1-2026-10-31/` includes native pins,
all Python sources, libraries and raw prerequisite archive; every file rehashed.
Stage tests cover both source calibrations/proofs and policy/queue/count/proof/
process/cancel refusals before overload. Deployment controls cover copied dry-run,
existing-package overwrite rejection, wrong host/lease and tampered source
rejection before device I/O. Python-O execute is explicitly refused so all leased
runner assertions remain active. Tests are offline and do not prove physical
startup/capture scheduling.

Next safe authorized step is one bounded physical attempt with fresh EKF/DIOT
identity/management/ownership checks under sorted local station+board locks and
remote canonical board lock, using this frozen version only. No FPGA programming,
reset or persistent write. Preserve every failure; unknown cleanup retains leases.
Record independent final NIC/process/PCS state and lease release, hash raw results,
and run whole audit. No repeated trial of this unchanged hardware version.

## Physical V1 attempt — FAIL, restored

ONE frozen V1 attempt on2026-10-31 reached both100k generators, then parser
rejected two legitimate kernel `errors: 0` fields (Current and Result) because it
required exactly one. Kernel durations1250190/1250255us; command2.525694484s.
No final native sequence accounting or recovery probes: no contention PASS.
Twelve undo/two V2 restoration checks and final3NIC/PCS/process/XDP cleanup passed;
all local/remote leases released and local reacquisition passed. Prior qualification
results unchanged. Evidence `evidence/kd09-contention-hardware-v1-2026-10-31/`.
Whole audit preserves REPLAYED_FIXTURE_FAILURE. Next is an offline versioned
parser correction for exact Current/Result locations with conflict/nonzero/
extra-field negatives. Do not repeat the unchanged V1 hardware attempt.

## Parser V2 correction and new frozen version

Separate V2 normalizer requires exactly one Current header, one100000pkts-sofar
line with errors0, one Result rate/error line with errors0, and exactly two error
fields total in that order. Both must agree and be zero; extra/missing/nonzero/
misplaced fields reject. Original V1 normalizer and physicalFAIL remain unchanged.
V2 accepts actual archived kernel text with unchanged count/time/overlap/cleanup
checks. Nine damaged variants reject. V2 executor/transaction/stage/reviewer/runner
are separate and require generator_parser_version2; no retroactive V1PASS.

Coupled V2 lifecycle and synthetic whole-archive replay pass; cross-version receipt
rejects. New package `evidence/kd09-contention-deployment-v2-2026-10-31/` is frozen
with all hashes rechecked and dry-runPASS. Review evidence:
`evidence/kd09-contention-parser-v2-review-2026-10-31/`.
No hardware this checkpoint. Next safe authorized step is ONE V2 physical attempt
under all existing leases/fresh identity checks, with the same200k traffic and
unchanged deadlines/cleanup/restoration. V1 is never rerun or relabelled.

## Physical V2 and independent replay — PASS, stage complete

ONE frozen corrected-parserV2 attempt passed whole independent audit on2026-10-31.
Both sources offered1000001514B frames at requested80000pps; kernel durations
1250191/1250362us and overlap1250191us. Received53578+48015=101593unique; missing
46422+51985=98407 exactly equals output0 lifetime64 overflow delta98407. Background0,
no integrity/native/NIC/PHY errors and no new link/reset/inactive events.
Two attached byte-exact60B probes recovered with RX[0,1,1], overflow0 beforeACK;
complete native EOF/returncode0 and raw whole windows independently replayed.
Twelve undo/two V2 configuration-only restoration checks and finalclean/PCS passed.
All leases released/localreacquirePASS; no FPGA/reset/persistent writes.

Evidence `evidence/kd09-contention-hardware-v2-2026-10-31/`; whole status
PASS_REPLAYED_CONTENTION200000_PARSER_V2_CONFIGURATION_RESTORED. V1FAIL unchanged.
Consolidated11archive replays now7wholePASS/4preservedFAIL. This authorized finite
contention/recovery stage is complete. No repeat or additional hardware scope is
scheduled. Long-duration/multiple-load contention/fairness/full11port/CPU and
calibrated wire timing remain outside this qualification.
