# KD09 qualification checkpoint — 2026-11-04

The bounded finite-size and three-port cyclic test stage is complete. One source
passed 100,000 frames each at 60, 512 and 1514 bytes without FCS, requested
80,000 frames/s. A separate 10-second cyclic run passed 800,000 frames per source,
2,400,000 total, across all three SFP ports using 1514-byte frames.

A separate finite two-to-one overload/recovery trial also passed on2026-10-31:
200000offered1514B frames,101593received and98407missing exactly matched output0
lifetime64 overflow. No background/integrity/NIC/PHY errors; both attached60B
recovery probes delivered byte-exactly with RX[0,1,1] and zero new overflow.
This is expected-congestion PASS, not lossless forwarding under oversubscription.

The2026-11-04 ten-second two-to-one extension also passed:1600000offered,
812743received and787257missing exactly matched output0 overflow. Both recovery
probes/rawwholeaudit/V2restore passed. This extends the finite window to10s;
multi-minute/hour soak, varied-load behavior and fairness remain unqualified.

All successful trials include native sequence checks, FPGA and NIC accounting,
private ACK ownership, V2 configuration restoration and independent raw replay.
The board retains KD09 with CPU disabled; all hardware leases are released.

| Trial | Whole result | Scope or preserved failure |
|---|---|---|
| Single 20kpps, 1s, 20k frames | PASS | Quiesced fixture, complete sequence/raw accounting |
| Single 20kpps, 5s, 100k frames | FAIL | Traffic passed; original restoration guard rejected newly active profiles |
| Single 80kpps, 1.25s, 100k × 1514 B | PASS | 151,400,000 native bytes |
| Single 80kpps, 10s, 800k × 1514 B | PASS | Complete native/raw/V2 restore replay |
| Cyclic V1 | FAIL | Baseline masks `[7, 0, 0]`; cyclic generator never started |
| Cyclic bounded-settling V2 | FAIL | First ACK caused normal detach, incorrectly rejected before remaining ACKs; results incomplete |
| Cyclic ACK-phase V3 | PASS | All 2.4M sequences checked, complete evidence and restoration |
| Single 80kpps, 1.25s, 100k × 60 B | PASS | 6,000,000 native bytes |
| Single 80kpps, 1.25s, 100k × 512 B | PASS | 51,200,000 native bytes |
| Contention V1 | FAIL | Kernel emits two errors fields; parser expected one; native final/recovery incomplete |
| Contention parser V2 | PASS | 200k offered;101593received+98407output drops; two byte-exact recovery probes |
| Contention10s | PASS | 1.6M offered;812743received+787257output drops; both recovery probes |

Earlier failures remain unchanged. The later PASS does not establish the cause
of historical intermittent 20k loss. Pre-load link transitions remain visible in
archived complete windows. Traffic accounting starts at a selected complete,
stable baseline and requires zero NEW link/reset/inactive events and overflows.

Reproduce offline with `python3 scripts/summarize_kd09_qualification.py`.
This independently replays twelve archives, compares saved audits, verifies raw
hashes, lease release and retained bitstream SHA. Results:
[matrix JSON](../evidence/kd09-qualification-matrix-v5-2026-11-04/matrix.json) and
[exact size/byte coverage](../evidence/kd09-qualification-matrix-v3-2026-10-28/size-coverage.json).
No hardware access is needed for replay.

Configuration: XC7A200T, three SFP, W8/125MHz/4KiB/64-entry FDB, CPU disabled,
UART9. Bitstream SHA-256:
`cad0cdcde78cb3d90dbe38385e77d5292b7d4d2ef2f65716a334337a687fcb8a`.
Resources/timing belong to the unchanged routed image; see the
[bitstream record](../evidence/panel3-kd09-bitstream-v1-2026-10-26/result.json).

The results do not qualify full 11-port/CPU operation, maximum packet rate for
small frames, multi-minute/hour contention, multiple offered loads and fairness, calibrated wire pacing/latency/
jitter, unbounded soak or power-loss recovery. At requested 80kpps, theoretical
wire occupancy is 53.76 Mb/s for 60 B, 343.04 Mb/s for 512 B and 984.32 Mb/s for
1514 B. Kernel elapsed time is not independent wire timestamping.

The authorized finite contention/recovery stage is complete. No identical hardware
repeat is pending. This checkpoint schedules no additional physical scope.
