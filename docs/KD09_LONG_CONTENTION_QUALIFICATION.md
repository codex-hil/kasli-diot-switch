# KD09 ten-second contention continuation — 2026-11-04

After the completed1.25s contention/recovery stage, user “Go” requests continued
work. Next bounded extension: two sources each8000001514B frames at requested
80000pps, nominal10s, at least9s observed generator overlap. Fixed topology
remains enp23s0+enp25s0→enp21s0. No new FPGA build/program/reset/persistent write.
Same ownership/quiet/sourceproof/NIC/rawCRC/lifetime64 conservation/V2restoration
and lease rules apply. This finite extension does not qualify unbounded soak.

Separate native entry `--execute-contention-long-v1` accepts only800k/800k,1514B,
35sRX, queue1or2, fixed source order and privateACK. Existing100/100k parsers
remain unchanged. Bitmap arrays are unchanged; each800k stream uses the already
qualified bounded sustained sequence initializer. No RSS/ring/affinity tuning.
The shared native source defaults remain20s/ordinary two-source scorer; only the
new compile-time entry selects35s and the explicit800k scorer. Frozen old binaries
remain untouched. Small local C builds reuse the existing fastpath sysroot.

Offline standalone contract/scorer tests:1.6M interleaved sequences, duplicate,
invalid tuples/privateACK/legacy refusal controls PASS; old100 and100k contract
controls PASS; full candidate and legacy shared native self-tests PASS without
socket/BPF. Pure Python long-profile accounting and rejection checks PASS. Exact
plan values:10s nominal,9s minimum overlap,12s whole command,35sRX, background16.
Both source sequence integrity and expected output-only drop conservation plus
byte-exact recovery remain mandatory.

Evidence: `evidence/kd09-contention-long-native-v1-2026-11-04/`. No hardware
operation or device lease in this checkpoint. Candidate is NOT hardware-admitted.
Next: separate closed800k fan-in generator+Current/Result parser,35s transcript/
deadline/backend/stage wiring, coupled and independent whole replay qualification,
then new frozen version before one leased physical attempt. Do not pass800k into
existing100k live paths or relabel synthetic output as physical evidence.

## Generator, transcript and timing components

Separate800k fan-in profile is recognized only under its explicit new name;
unprofiled800k and wrong geometry/topology remain rejected. Current/Result parser
requires both zero error totals, exact count, kernel busy+idle/start-stop within
2us, >=9.5s actual per-source duration, <=12s complete command and >=9s overlap.
Short profile/parser paths remain intact. Kernel timing is not wire timestamping.

Separate800k transcript validates complete per-source sequence counts/nativebyte
accounting and private ACK ordering; the100k transcript rejects800k output.
Owned child transport tests exercise actual pipes/EOF/stderr/exit/cancellation
with synthetic results; they do not prove35s physical timing. Generation admission
requires12s command+1s drain+.3s reserve within the native35s window. The final
3.9s+.75s+3.9s+.3s post-FINISHED reservation and9s softwareACK guard are unchanged.

11long-component tests passed (contract, generator, transcript, deadlines and
actual synthetic childpipes), plus the full existing contention regression suite.
CLI dry-run passes with no module/NIC/device access. Evidence:
`evidence/kd09-contention-long-components-v1-2026-11-04/`.
Next: long backend/executor/stage/V2fixture and independent whole replay, followed
by source/native/prerequisite freeze before ONE leased physical trial. NoHW or
shared lease acquisition at this checkpoint; no long-profile HW admission yet.

## Coupled execution, independent audit and frozen deployment

Long backend/executor/V2transaction/stage/root runner now bind the explicit800k
native35s tuple, pinned candidate binary and raw prior short-contention physical
PASS. Source calibration/proofs remain1000 each per source; ordinary paths and
old frozen binaries are unchanged. Long kernel and native accounting total1.6M
frames; after pressure both60B probes and recovery-only raw counters are required.

Synthetic coupled/whole-archive tests exercise actual pure components plus
injected device callbacks; checksum-valid synthetic raw packets are labelled
synthetic. Exact long start intent/native hash/35s declaration are independently
checked, along with generator/transcript/sourceproof/quiet/V2restore/finalcleanup/
lease receipts. Mutating counts, owner, ACK, EOF, native hash, duration or profile
rejects even with recomputed result hashes. These are not physical10s results.

Frozen `evidence/kd09-contention-long-deployment-v1-2026-11-04/` includes native,
sources, libraries and raw short-contention prerequisite. Relocated dry-run,
source hash/context/overwrite refusal and entire contention regression passed.
Review: `evidence/kd09-contention-long-freeze-review-v1-2026-11-04/`.
Next authorized step: ONE bounded physical run under all existing local EKF/DIOT
and remote canonical leases after fresh identity/management/process checks.
No programming/reset/persistence, no unchanged retry; unknown cleanup retains
leases. Fetch/hash and independent whole audit required before any PASS claim.

## Physical result — PASS, bounded extension complete

ONE frozen10s attempt on2026-11-04 passed independent whole audit:
PASS_REPLAYED_LONG_CONTENTION1600000_V2_CONFIGURATION_RESTORED.
1600000offered1514B frames at80000pps/source;812743received and787257missing,
exactly787257congested-output0 drops. Source unique counts438518/374225; missing
361482/425775. RX[0,800k,800k], background0, no integrity/native/NIC/PHY errors or
new link/reset/inactive events. Kernel durations10000177/10000135us, overlap
10000104us, command11.198365507s. Two attached60B probes byte-exact/recoveryRX
[0,1,1]/overflow0 beforeACK, complete nativeEOF/exit0.

12undo/2V2configuration-onlyrestore/final3UP/promisc0/noXDP/nochildren/pktgen/
PCSready passed; ALLleasesreleased/localreacquirePASS. NoFPGA/reset/persistent
writes. Evidence `evidence/kd09-contention-long-hardware-v1-2026-11-04/`.
Consolidated12archives replay8wholePASS/4preservedFAIL. Authorized10s extension
COMPLETE; no further hardware step scheduled. Multi-minute/hour/multiple-load/
fairness/full11portCPU/calibratedwiretiming remain outside this finite result.
