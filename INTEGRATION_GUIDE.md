# Integration guide

Version `prototype-v0.1-development`, XC7A200TFFG1156-3.
Selected deployment: **8 DIOT + SFP0..2 + one internal CPU port**. SFP3 is excluded.
Linux/RISC-V and ESPHome projects were not modified. A separate panel3 switch
diagnostic is loaded in SRAM on the EKF fixture; full11 deployment remains
unqualified. See current hardware evidence in README.md.
The stream/Wishbone prototype exists; DMA/drivers and SoC coimplementation do not.

## Autonomous boundary

Forwarding, learning, queues and port masks run without CPU firmware or an OS.
The final platform must supply hardware clock/SFP/I2C/reset startup and a safe
pinout. JTAG-loaded operation can be standalone after configuration; the original
flash-select wiring separately prevents unattended cold boot from that flash.
The current benchmark top exposes temporary logical I/O and is not board-safe.

The generator's global sys BUFG must drive **both** PHY system logic and
switch_system.clk. `scripts/check_generated_clock.py` checks generated wiring;
`scripts/check_sysclock.tcl` checks the routed global buffer and rejects raw-clock
fanout. Each recovered RX clock remains independent. See CDC_REVIEW.md before
interpreting internal timing or endpoint classification as board signoff.
Independent clock trees use bounded datapath/skew constraints, not async clock groups.

## CPU/MAC stream

CPU ingress and egress are 8-bit VALID/READY/LAST streams without preamble/FCS.
Ingress includes an error/abort input. Hold VALID/data/LAST stable through stalls.
The switch CPU adapter pads and appends FCS on injection, and strips FCS for host
reception. The PHY-like physical ports carry full framing to/from LiteEth PCS.
Do not add another FCS generator/checker between this logical boundary and a host
MAC without explicitly disabling duplicate framing in that integration.

The host queue is bounded and independent of other outputs. Stalling the host
must not block physical forwarding. Tests cover host-directed unicast, MAC moves
to the CPU, CPU injection and stable data under host backpressure. Unknown and
broadcast traffic can reach the CPU under the flood/mask policy; known unrelated
unicast is not forced through it. Optional mirroring is not implemented.

Attach a suitable SRAM/DMA host MAC and its Linux driver in a separate integration
copy of the SoC. Wishbone register management alone is not a packet DMA interface.
ESPHome can later control the same CSR contract; its runtime must not become a
forwarding dependency. No driver ABI or production DMA addresses are assigned.

## Implemented register contract

register_interface uses Wishbone Classic, 18-bit **word** address, 32-bit data and
four byte selects. Bits17:10 select ConfigBus device, bits9:0 select its register.
For byte-addressed software: byte_offset = 4*((device<<10)+register).
Read timeout is 31 waiting cycles and terminates with ERR. The bridge waits for
STB/CYC release after ACK/ERR and does not duplicate a held request. Pipelined
Wishbone is not supported.

| Device | Current use |
|---|---|
| 0 | Existing SatCat5 switch/FDB configuration; use definitions from the pinned adapted source |
| 1 | Per-port interval statistics, 16 words per port; physical ports first, CPU last |
| 2 | Existing switch-wide error statistics |
| 3, register0 | Administrative enable mask: bits0..P-1 physical, bitP CPU |

For P=11 the CPU is bit11. All-port mask is 0x00000fff; physical-only mask is
0x000007ff. Device3/register0 is Wishbone word address3072, byte offset0x3000.
The reset mask is compiled as DEFAULT_PORT_MASK; the default enables all P+1
ports. Select a loop-free topology before connecting redundant paths; there is
no STP or automatic loop prevention. Disable old paths first, wait for domain
settling/queued-traffic disposal, then enable a replacement path; one mask write
is not an atomic cross-port topology commit. Disabling CPU traffic leaves management
available. Mask snapshots accompany packets; disabling/downing a port resets
its TX queue. Port statistics can reset with that port.

For device1, write any register to request snapshot/interval reset, allow at least
128 sys cycles for settling in the tested operating-clock conditions, then read
the coherent snapshot for each RX/TX bundle. A closed-loop mailbox holds data
until acknowledged. Do not issue repeated refreshes faster than this interval:
pending requests coalesce, so interval history is not conserved under arbitrary
polling. A stopped port can retain an older coherent snapshot until restart or
clear it on link/reset. There is no busy/ready/freshness CSR and no globally
atomic all-port snapshot. Production drivers need an explicit stopped-port and
freshness policy. See CDC_REVIEW.md and the snapshot regressions.

| Port-relative register | Current meaning |
|---|---|
| 0/1 | Broadcast bytes/frames RX |
| 2/3 | Total bytes/frames RX |
| 4/5 | Total bytes/frames TX |
| 6 | Packed saturated 8-bit PHY errors, TX overflow, RX overflow, combined frame-integrity errors, from most to least significant byte |

These are not dedicated wide CRC, lifetime drop, link-event or FDB hit/miss
counters. Traffic/error counters also use the SatCat5 port-boundary byte
convention; CPU payload byte counts differ from physical framing overhead.
Timed FDB aging and the complete required diagnostic set remain open.

## Four-core resource context

The read-only existing report is
`/home/codex-hil/kasli-v11-linux/variants/smp4-eth/build/vivado/gateware/kasli_linux_utilization_route.rpt`.
It is Vivado2025.2 on **XC7A100T FGG484 -2**, not the DIOT package/DDR target.
It measures 19861 LUT, 17361 FF, 51 BRAM36, 16 DSP, 8 BUFG, 2 PLL and 1 MMCM.
The corrected 11-port synthesis uses 22 BUFG / 7 PLL / 6 MMCM. Naive addition gives
30 BUFG / 9 PLL / 7 MMCM before removing/reusing the old SoC Ethernet PHY.
This indicates nominal count headroom, not clock-placement compatibility.
Logic/BRAM arithmetic likewise cannot establish integrated timing or DDR support.

The real integration build must:

1. Export an exact read-only four-core SoC snapshot into this repository, preserving
   CPU/cache/debug/memory configuration and source revisions.
2. Adapt the integration copy to DIOT package, audited DDR pins and clock startup;
   replace its old Ethernet connection with the internal switch CPU stream.
3. Synthesize and place/route the combined design; report complete hierarchical
   switch totals and independently enforce half-device subsystem ceilings.
4. Verify timing, CDC, clock resources, DDR operation and CPU boot. If limits fail,
   measure cache/debug/peripheral/BRAM optimizations without silently reducing cores.

No combined target, DMA driver, ESPHome driver, DDR port or successful coexistence
is claimed. Future physical testing follows HARDWARE_TEST_PLAN.md and the shared
Kasli lock through programming/reset/testing/restoration. Persistent flash/OTP
writes are not part of the current prototype procedure.

## PHY error contract

Physical rx_error now invalidates its whole in-flight frame, including an error
on preamble/SFD, final FCS or the first idle termination cycle, even when the
received bytes have correct CRC. An isolated idle error remains diagnostic and
does not mark the next frame. The internal adapters carry an RX-domain frame
abort; do not replace it with the stretched diagnostic rxerr or truncate data.
The external switch_system and CPU port signatures remain unchanged. Current
combined frame-integrity statistics are still not dedicated wide CRC counters.

KD03 diagnostic opt-in(2026-10-23): EXTENDED_RX_DIAGNOSTICS=true expandsDEV4 banks
toCOUNT8/32wordstride. Hardware panel build uses --switch --counters
--reject-counters --switch-width 8. UART length211/version3, three physical banks;
last3counter fields are mutually exclusive reject_data_only/reject_metadata_only/
reject_both. Sum modulo2^64 must equal fifo_overflow. Data-only means data-safety
predicate failure,including size/sticky guards,not necessarily exhaustedBRAM.
Under inherited shared lease, capture_panel_counters.py and wait_panel_ready.py
require --version 3 for this runtime. Their default remains version2. Group and
single RX validators select the exact5/8field schema,retain strict link/deadline/
error gates,and reject a mismatched protocol rather than guessing readiness.
Private diagnostic load bundles pin both readiness and capture version3 defaults;
source/NIC/native mapping proof reuse requires the same artifact/flow/queues.

## Optional first-fault diagnostics (offline-qualified components)

`FIRST_FAULT_DIAGNOSTICS=true` requires `EXTENDED_RX_DIAGNOSTICS=true`. DEV4
keeps a 32-word stride per bank; registers 4–19 contain eight 64-bit counters,
20/21 contain the separate first-fault word (low/high), 22 is reserved. All nine
words share one source-domain mailbox capture and generation. Metadata is not a
monotonic counter: local FIFO reset clears it independently of lifetime counters.

Panel generation: `--switch --counters --reject-counters --first-fault
--switch-width 8`. Opt-in UART KD04 is 235 bytes; KD02/KD03 defaults remain
available. `scripts/decode_panel_first_fault.py` decodes KD04 and reports raw and
decoded metadata separately from eight counters. General capture/readiness/load
helpers are not yet KD04-enabled. Do not deploy until full mixed simulation and
fresh synthesis/implementation/CDC checks pass. See
[evidence](evidence/first-fault-metadata-export-2026-10-23/README.md).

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

## 2026-10-23 — physical KD04 SRAM smoke PASS

Qualified KD04 bit8ef6027b...000d10e6 loaded and retained under all3shared
EKF/DIOT leases, physical JTAG/USB/NIC identity verified.24finiteframe casesPASS;
coherent UARTKD04 final links7, RXEOFdelta11/11/13, all error/reject/dropdelta0,
first-fault words0. Initial settling windowlink0 retained, nextboundedwindow7.
KD03 fallback pinned but unused; normalexit0/allleasesreleased. No SFP/NIC/clock/
flash policy changes. [Raw evidence/audit](evidence/panel3-firstfault-smoke-v1-2026-10-23/README.md).
Prior14physical losses remain unresolved. Next fresh mapping/source proofs and
changed KD04 bounded sustained diagnostic, not unchanged KD03 repetition.

## 2026-10-24 — experimental panel ingress4KiB generator

Panel generator now accepts `--ingress-kbytes 4` with switch enabled. Default2KiB
HDL/ROM remains byte-identical;4KiB differs only by explicitIBUF_KBYTES4,2invalid
CLIcontrolsPASS. New label ends `-w8-ib4`, preserving earlier artifacts.
[225input frozen build](evidence/panel3-switch-firstfault-ib4-v1-2026-10-24/README.md)
is running on Dell under sharedbuildlock; no resources/timing signoff yet.
No bitstream/HWchanges. This is a headroom mitigation experiment, not a claim
that physical rootcause is fixed. Existing2KiB image remains the fallback.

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

### Optional TX overflow lifetime bank (2026-10-24, not deployed)

`switch_system.TX_OVERFLOW_DIAGNOSTICS` defaults to false. When enabled,
ConfigBus device 6 exposes one coherent bank of P+1 64-bit counters: physical
ports 0 through P-1 followed by CPU P. The existing diagnostic CSR layout
applies: word 0 request/status, 1 generation, 2 count, 3 schema, then low/high
words per counter. Reads/snapshots do not consume totals; global reset clears
them; arithmetic wraps at 64 bits. Disabled device 6 has no responder.
Counters sample the native `pktout_overflow` pulses in `core_clk`, before
legacy error-toggle conversion. Existing diagnostic mailbox carries the held
snapshot to ConfigBus. This counts output FIFO overflow events; it does not
count PHY errors, ingress rejects or arbitrary egress losses.

This change does not export device 6 in KD04 UART packets. A new versioned
poller/decoder, live overflow conservation simulation, CSR integration checks,
and fresh implementation/CDC/timing qualification remain required before HW.
No new resource or timing result is claimed.

### Opt-in KD05 components (not yet integrated/deployed)

`PanelRxTxPoller` owns one Wishbone bus and sequentially acquires three KD04 RX
banks then one four-counter device6 TX bank. It publishes only when both stages
succeed; failures set valid0 and source1=RX/source2=TX, keeping previous data.
Snapshots occur at separate times. `PanelRxTxTelemetry` latches a271-byte KD05
packet: magic/version/sequence/link/flags (6bytes), three RX generations
(12bytes), TX generation(4bytes), RX3x72bytes, TX4x8bytes including CPU, XOR
checksum. Flags: error[2:0], error_source[4:3], reserved[6:5]=0, valid[7].
`decode_panel_rx_tx.py` validates structure/checksum and suppresses invalid
counters. Legacy KD02/03/04 components are unchanged. Top wiring, full combined
Migen/VHDL/UART simulation, stream capture/provider and fresh physical
implementation checks are still pending.

Current EKF DIOT SRAM after2026-10-24 finite smoke: KD05 3SFP/W8/4KiB, CPUdisabled, SHA7d7ce9ec7752f02e1449c06674f5984fd9f1de37fb9989edf5fdb1b4822d9e4e. Use explicit --version5 for passive capture/readiness. Prior native load wrappers defaulting to KD04 do not automatically qualify this runtime. Shared local EKF+DIOT and remote USB1-1 lease required across UART/network/programming/reset. Qualified rollback KD04 4KiB SHA36d8f31d...6e39097d remains available.

### Optional extended low-TX diagnostics / KD06 (not yet panel-integrated)

`switch_system.TX_REJECT_DIAGNOSTICS=true` requires lifetime TX diagnostics.
For N=P+1, device6 words represent5N64bit values: overflow0..N-1; then data-only,
metadata-only,both for each port (3N); then first-data-rejection metadata (N).
For3physical+CPU, COUNT20:16event totals+4metadata. Metadata has existing
first-fault64bit format; local FIFO reset clears it independently of lifetime
source counters. HBUF0 currently; exported reasons refer to low queue only.

Migen components accept `with_tx_reject=True`, expecting20word bank. KD06 is
399B: same22B header/generations asKD05; RX216B; TX160B; XORbyte. TX first4totals
at offset238,12cause totals at270,4metadata at366. Host decoder rejects bad
cause conservation or first-fault format, hides invalid payloads. LegacyKD05
defaults unchanged. No panel CLI/bitstream/hardware admission forKD06 yet.

### Optional RX spacing prototype (2026-10-25)

`RX_SPACING_DIAGNOSTICS=false` by default in switch_system/ethernet_port. True
adds one passive monitor + DEV9 mailbox/CSR per physical port, with bounded
readout timeout/cancel. Reset observation is a trailing optional RX-domain input;
platform must wire actual RX reset/link observations before qualification. DEV9
uses32 WORD registers per port; full schema/address conventions and read protocol
are in docs/RX_SPACING_CSR.md. No new UART version or hardware image yet.
Logical on/off forwarding equivalence and stopped-source timeout/isolation PASS.
Complete resource/CDC/reset-CE implementation review remains required. Existing
Linux/ESPHome projects are untouched.
