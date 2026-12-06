# Kasli DIOT L2 switch prototype

**Prototype with physical panel-port tests; not a qualified 11-port release.**
Existing Linux/RISC-V and ESPHome projects remain unchanged.

Current KD11 checkpoint (2026-12-04): **8 virtual generators/analyzers + 3 SFP**,
CPU disabled, qualified **16 KiB output queues**. Native protocol/CRC, resource,
routed timing/skew and reviewed CDC/reset gates pass. The tested image completed
independently audited physical trials: SOAK17 (4,134,144 NIC frame copies,
16 x 20 s rotating-analyzer acquisition windows plus control) and CAPACITY8
(688,128 NIC copies, all eight analyzers, seven concurrent sources x 4096 frames,
16,000 generator cycles). Both sessions have zero missing/invalid/duplicate/
reordered frames or kernel drops in the checked streams.

CAPACITY8 configured aggregate wire demand per physical output is
461.686--506.544 Mb/s, depending on the selected source clocks. This is a finite
verified operating point, not measured maximum throughput, uninterrupted
line-rate, latency or standalone cold-boot qualification. The earlier 648 Mb/s
trial remains failed at the slow virtual output; it is not waived by this result.
All eleven flood-output byte-clock budgets are checked before new traffic.
See the [finite qualification receipt](evidence/kd11-capacity8-native-load-v1-20261204/completion-receipt.json),
[independent raw review](evidence/kd11-capacity8-raw-review-s10-v1-20261204/artifacts/review.json)
and [KD11 history and scope](docs/KD11_VIRTUAL_PORTS.md).

The tested KD11 image is **not retained after the bounded trials**: mandatory
KD09/host-configuration restoration passed and all owned leases were released.
Programming/reset/UART/network still require all canonical shared locks;
consumed one-attempt artifact workspaces must not be rerun in place.

Current retained SRAM is **KD09**, three physical SFP ports, W8/4KiB buffers,
CPU disabled, trace0 and passive RX interval telemetry (UART9).
On2026-10-27 ONE10s three-port cyclic1514B trial passed **2400000/2400000**
unique frames (800000/source, requested80000pps/source), three native sequence
checks/returncodes0, zero loss/errors/overflow/background/new link/reset events.
Independent whole raw replay including source proofs, bounded pre-load settling,
private ACK ownership and V2 configuration restoration PASS. All leases released.
On2026-10-31 ONE corrected-parser two-to-one overload trial passed:200000
frames offered,101593 received,98407missing exactly matched output0 overflow;
zero background/integrity/NIC/PHY errors. Two attached60B recovery probes passed
with no additional drops. Whole independent replay/configurationrestore PASS;
all leases released. This finite1.25s trial is not fairness/long-duration signoff.
On2026-11-04 ONE10s two-to-one extension passed:1600000offered1514B frames,
812743received plus787257missing exactly matched output0 drops; both attached
recovery probes/rawwholeaudit/V2restore PASS. All leases released. This finite
10s result does not qualify multi-minute/hour soak or fairness.
See [qualification matrix](docs/KD09_QUALIFICATION_MATRIX.md) and
[physical evidence](evidence/kd09-cycle-ack-fixed-hardware-v1-2026-10-27/README.md).
Separate2026-10-28 single-source60B and512B trials each passed100000/100000frames,
6000000 and51200000 nativebytes respectively, at requested80000pps.
Kernel times1.250059s/1.250056s; whole raw/V2restore replaysPASS.
This is finite3port/1514B and single60/512B qualification, not full11/CPU/minimum-frame
wire-rate/independentwiretiming signoff.

Historical finite and pressure diagnostics below retain their original scope.
On2026-10-26 all24 finite broadcast/unknown/learned forwarding cases passed,
with zero new CRC/PHY/overflow/link-reset errors. All three passive RX monitors
observed two maximum-size frames and one interval each.
See [current state](HARDWARE_STATE.json) and [KD09 physical smoke](evidence/panel3-kd09-smoke-v1-2026-10-26/audit.json).
One KD09 two-source control passed200/200frames at requested20kpps/source.
Passive sourceRX intervals reached1538cycles (nominal12.304us), despite requested50us
spacing. One bounded80kpps/source pressure trial recorded107received+93missing, matched
by93destination queue overflows, with complete56row first-reject history.
Overflow93 remains, but a port0 link/reset event was observed during AF_XDP teardown and
invalidated local history; the complete frozen history is archived. Later attached recovery and finite10s cyclic qualification are recorded in the matrix above.
The cause of historical intermittent20k loss remains unresolved.

Earlier tests on the EKF-attached Kasli DIOT with three FS SFP-GE-T modules
passed 1000BASE-X bring-up and hardware switching. The earlier `panel3-switch-v3-w8`
image used version2 UART telemetry and a64-bit core datapath; it passed24finite
frame cases and three10kpps streams. With a PACKET_MMAP receiver, three80kpps
streams of1514-byte frames passed
100,000sequences each without host or FPGA errors in the finite run.
Minimum-frame high-request tests are limited by EKF generation and I210 receive
overruns; full minimum-frame wire rate is NOT_TESTED. Earlier W8 one-overflow
FAIL remains recorded. See [current hardware evidence](evidence/panel-ring-hardware-summary.json).
Finite tests
include byte-exact directed frames, 576 ordered burst frames with exact ingress
counter conservation on the earlier W4 image, and a full-duplex pair with 100,000 sequence-checked
1514-byte frames in each direction. Host receive intervals estimate about
984 Mb/s per direction; this is not calibrated hardware timestamping or a
long-duration/minimum-size qualification. See [hardware results](TEST_RESULTS.md)
and [full-duplex evidence](evidence/pktgen-duplex-summary.json).

A separate AF_XDP native zero-copy test passes three sequential trials of
10,000 frames each at requested 10,000pps: 60, 512 and 1514 bytes without FCS.
All 30,000 sequences arrived with exact FPGA ingress conservation and clean
NIC deltas. Dedicated NIC background is temporarily quiesced; configuration
and profile integrity are independently verified after restoration. These
finite one-way trials do not qualify sustained or minimum-frame wire rate. See
[isolated AF_XDP evidence](evidence/ekf-quiesced-10k-matrix-hardware-2026-10-22/summary.json).

Non-quiescing AF_XDP tests also pass 240,000/240,000 frames across 60/512/1514-byte
trials at requested 80,000pps, with NetworkManager left running. Aggregate FPGA
excess is reported separately; static policy/profile integrity passes. This is a
distinct RX scope without exact runtime-restoration or total-ingress claims.
[Evidence](evidence/afxdp-background-80k-hardware-2026-10-22/summary.json).

AF_XDP duplex passes **80,000/80,000 frames in each direction** for 60/512/1514 B
at requested 80,000pps per direction: 480,000 test frames total, no new FPGA/NIC
errors. Host generators overlap and FPGA/NIC snapshots are shared. These are
finite duplex trials, not sustained or full-rate qualification.
[Evidence](evidence/afxdp-duplex-80k-hardware-2026-10-22/summary.json).

The reset-fixed learning implementation for **11 physical ports + CPU** passes
internal routing, resource and CDC bounds: 32,366 LUT, 47,146 FF, 24 BRAM,
WNS +0.351 ns, WHS +0.043 ns on Vivado2025.2 / XC7A200TFFG1156-3.
Its exact source and limitations are in
[implementation evidence](evidence/macreset-v2-learning-qualification.json).
This full-port benchmark still has temporary boundary pins; it is distinct
from the three-panel-port board image and does not prove integrated SoC fit.
The reset-fixed FLOOD_ONLY benchmark also passes internal bounds: 30,098 LUT,
45,489 FF, 24 BRAM, WNS +0.569 ns and WHS +0.051 ns. See
[FLOOD_ONLY evidence](evidence/macreset-v2-flood-qualification.json).
Earlier W4 high-rate failures are preserved in
[loss accounting](evidence/pktgen-cycle-summary.json). Long-duration and
minimum-frame wire-rate qualification remain open. Older RXER, RXDIAG and
FDB-v1 records remain frozen historical measurements of their own sources.

The mandatory [IP survey](FPGA_SWITCH_SURVEY.md) and three-candidate Vivado
comparison preceded implementation. The selected dataplane is SatCat5 with
LiteEth1000BASE-X PCS/GTP. Forwarding needs no operating system or running CPU.

Implemented in this separate repository:

- Store-and-forward learning bridge,64-entry FDB and bounded BRAM queues.
- FLOOD_ONLY build: no FDB hardware; all valid frames flood except to ingress.
- Minimal physical framing and an8-bit,READY/VALID/LAST CPU port without FCS.
- Wishbone Classic to ConfigBus,traffic/error statistics and port-enable mask.
- Real Artix-7 PCS/GTP elaboration,per-lane RX clocks and shared TX clock options.
- Directed,concurrent,overload,CRC,host-backpressure and digital PCS tests.
- PHY RX_ER rejects the entire frame even with valid FCS, before learning/forwarding.
- Reviewed CDC repairs: extended Gray FIFOs,local reset release,coherent statistics
  mailboxes and explicit routed delay/skew checks; see CDC_REVIEW.md.

Target part: **XC7A200TFFG1156-3**. Half-device ceilings are67300LUT,134600FF,
182.5BRAM36-equivalent and370DSP. GTP and clock resources are checked separately.
[RESOURCE_COMPARISON.md](RESOURCE_COMPARISON.md) contains actual synthesis/route
measurements; [TIMING_REPORT.md](TIMING_REPORT.md) separates internal timing from
board/CDC acceptance. Estimates are not reported as measurements.

The audited v1.0 PCB swaps SFP3 electrical TX/RX directions. Its requested
connector set therefore has an upper bound of **8DIOT+3SFP=11 independent links**,
pending physical qualification. Undocumented specimen rework is not assumed.
The separate flash-select defect prevents unattended boot from that flash;
JTAG-loaded standalone development remains possible. See
[HARDWARE_AUDIT.md](HARDWARE_AUDIT.md) for exact source connectivity and evidence.

Documentation:

- [Architecture and clock choices](ARCHITECTURE.md)
- [CDC repairs, endpoint review and limitations](CDC_REVIEW.md)
- [IP comparison and local adaptations](IP_CORE_COMPARISON.md)
- [Functional results and remaining coverage](TEST_RESULTS.md)
- [PHY-error repair and before/after tests](RX_ERROR_REVIEW.md)
- [EKF/NIC hardware test plan](HARDWARE_TEST_PLAN.md)
- [Managed-switch VLAN fixture and calculated limits](VLAN_FIXTURE.md)
- [LiteX/Linux/ESPHome boundary and register map](INTEGRATION_GUIDE.md)
- [Machine-readable resource evidence](evidence/subsystem-summary.json)
- [Acceptance status](ACCEPTANCE_STATUS.json) and [selected target](TARGET_CONFIGURATION.json)

## Reproduction

Shared Vivado instructions: /home/codex-hil/docs/toolchains/vivado.md. These
measurements use Vivado2025.2 and GHDL4.1.0 LLVM. Yosys is not the source of the
reported utilization or GTP implementation results. Exact dependency revisions
are in sources.lock.json; Python requirements and private tool hashes are pinned.

```sh
python3 scripts/fetch_sources.py
python3 scripts/setup_open_tools.py
python3 scripts/make_satcat5_adapters.py
make sim-prepare registers memory-model statistics tcam
make cdc-unit cdc-async
make sim-rx-error
make sim-directed sim-scale sim-phase
make sim-flood flood-overload stalled-host
make pcs
make traffic-target
make full-target
python3 scripts/summarize_systems.py
python3 scripts/verify_snapshot.py evidence/full-11-rxer-v1-learning-real
python3 scripts/check_resources.py evidence/full-11-rxer-v1-learning-real/synth_utilization.rpt
```

Use the prepared .venv for Migen/LiteX/LiteEth generation. Fast functional
simulation uses a SelectRAM word model separately checked against installed AMD
UNISIM models. Synthesis always uses the real7-series memory implementation.
Vendor simulation models and compiled tools are not distributed here.

The selected deployment is **8 DIOT + SFP0..2 + one logical CPU port**.
SFP3 is excluded by user decision; twelve-physical-port builds are comparison
points only. The defect is also acknowledged in [upstream v1.1 changelog](https://github.com/sinara-hw/KASLI-DIOT/issues/57#issuecomment-3311801816).

A full example,with physical11+logical CPU and explicitly shared DIOT reference:

```sh
.venv/bin/python gateware/make_shared_pma.py
.venv/bin/python gateware/generate.py --ports 11 --shared-tx --common-diot-ref
python3 scripts/check_generated_clock.py build/full-11-diot-shared/switch_top.v
vivado -mode batch -source scripts/benchmark_full.tcl -tclargs 11-new-learning-real 11-diot-shared 2
vivado -mode batch -source scripts/audit_route.tcl -tclargs 11-new-learning-real
```

Add --flood-only for its comparator,--forced-link for forced BASE-X,or
--port-mask 0x... for a compiled startup mask. Supported physical counts:
2,4,8,11,12. A logical CPU port is included in these prototype builds.
The third Tcl argument limits threads; a fourth argument synth-only omits P&R.
Use a fresh result label when sources change. New builds freeze their actual
HDL,generated Verilog/ROMs and hashes under source_snapshot/source_manifest.json.

## Acceptance still open

The implementation top exposes CPU/Wishbone/sys/reset as temporary logical
boundary I/O. It is **not a board-safe pinout**. NSTD/UCIO checks are retained;
no bitstream is generated and no clock-route DRC is waived.

Missing work includes timed FDB aging,remaining TX/byte/FDB/link-event lifetime counters,
a complete platform clock/I2C/SFP/reset startup controller,CDC/boundary signoff,
long-duration stress tests,physical media interoperability and actual four-core SoC
coimplementation. FPGA timing snapshots must be matched to their recorded
source hashes; subsequent bug fixes require a fresh implementation before use.
The accepted eleven-link deployment still needs physical and integration
qualification before release.
