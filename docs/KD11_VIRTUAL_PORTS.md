# KD11 virtual-port diagnostic — authorized 2026-11-04

## Current checkpoint — 2026-12-02

The active diagnostic is **eight virtual generators/analyzers plus three physical
SFP ports, with the CPU disabled**. The owner permits the full FPGA resource budget.
KD11 passed the complete finite physical smoke test on2026-12-02:
eight sequential generator/analyzer cases,72 exact60-byte NIC data frames
(three copies per frame across three physical NICs) and24 valid control replies.
Every analyzer reported good3, bad0, foreign0, no sequence/content/CRC errors,
and complete=true after disarm. Independent raw-byte review passed.
The host fixture was first qualified quiet:20seconds with zero packets/drops
on every test NIC and zero FPGA traffic-counter deltas. The full trial repeated
fresh quiet admission before loading the candidate. All12 temporary NIC actions
were reversed; two configuration/profile/management restoration observations passed.
Current retained FPGA image is KD09, fresh UART/mask7 validated, all own leases released.

Extended sequential qualification also PASS:24cases (all eight generators,
60/512/1514-byte frames,128frames/case),9216 byte-exact NIC data frames and96
valid control replies. Every generator's sent128/rejected0/idle status and every
analyzer's sourcegood128/last128, errors0/foreign0/complete1 were verified.
Independent evidence: `evidence/kd11-extended-physical-v1-20261202/physical-review.json`.
KD09 and host policy/profile/management restoration passed after this matrix.
Concurrent qualification also PASS:four cases with seven generators feeding the
remaining analyzer,512/1514-byte frames,256frames/source. Roles were swapped
(analyzer7/sources0..6 then analyzer0/sources1..7), covering all eight generators.
Independent raw review verified21504NICdata/92controlreplies, good1792 per analyzer,
each sourcegood256/last256, sent256 per generator, all errors/foreign0, and completion.
Seven native busy snapshots while sent<count and a common kernel-observed traffic
interval on each NIC prove the scoped overlap; no physical wire-timing claim.
Evidence: `evidence/kd11-concurrent-physical-v1-20261202/physical-review.json`.
Fresh KD09 and host configuration/profile/management restoration passed; own leases released.
This covers finite low-rate concurrent fan-in.
Sustained throughput, latency, line-rate and standalone cold boot remain unqualified.
After power loss the documented seven masked PCA9539 writes enabled SFP0..2;
no clock/profile/power changes were required. Earlier failed/partial trials remain
preserved and their errors were not waived.


The shared virtual admin candidate passes full native simulation: nine data
frames, three replies, exact bytes/CRC, and all three SFP streams equal to the
baseline. Routed setup is +0.044 ns, hold +0.050 ns and pulse +2 ns, with zero
failing endpoints. All 62 skew constraints are nonempty and passing; no blocking
DRC, path segmentation or router missing-path warning was found.

Raw routed CDC retains 121 CDC-10 and six CDC-11 findings. Exact two-stage
structure, 117 startup pairs, 549 hold next-state equations, 433 reset-mask LUT
outputs, four legacy reset input equations and the six independent functional/UART
status consumers have passed their scoped reviews. The final reset destination
physical clock-net census passed:143033 same-clock endpoints,264 asynchronous
preset endpoints terminating at44 already-reviewed receiving synchronizer pairs,
zero unclassified crossings. Digital CDC review is complete; raw findings remain
recorded; the partial physical results above do not establish full hardware qualification.
No timing or CDC threshold was relaxed.

The hash-verified 13-file candidate patch (682 lines) was applied after digital
qualification; every adopted RTL hash matches the native/synthesis candidate.
The main synthesis launcher now enables XPM_CDC exactly as the qualified build did. Heavy work stays on verified
Dell 192.168.2.20 with the pinned historical SSH identity. Board programming,
UART and network tests must use the existing shared device leases.

Current records:
- `evidence/kd11-current-qualification-20261120.json` (updated 2026-12-02)
- `evidence/kd11-shared-admin-qualification-v1-20261125/review.json`
- `evidence/kd11-shared-admin-frozen-inputs-v1-20261125/candidate.patch`
- `HARDWARE_STATE.json`

Physical evidence: `evidence/kd11-quiesced-physical-v1-20261202/physical-review.json`
and `outcome.json` in the same directory. The old active-baseline guard remains
unchanged; the scoped `.13` collector preserves exact management identity checks.
Next: native receive/accounting preparation for longer, higher-load concurrent tests, with the
same canonical leases, fresh quiet admission and required KD09/host restoration.

## Native acquisition checkpoint — 2026-12-04

Native C byte/sequence accounting passed offline replay of28 archived physical
cases/30720 NIC payloads and corrupt/drop/duplicate/reorder/truncation refusal
fixtures, also under undefined-behavior instrumentation. Native acquisition
passed an actual three-NIC idle test under all canonical leases:16MiB per socket,
zero received/kernel packets/drops, full UART quiet interval and two successful
host configuration/profile/management restoration observations. No FPGA loads.
Evidence: `evidence/kd11-native-capture-idle-v1-20261204/independent-review.json`.
The current retained KD09 UART was again valid with all three link bits set.
Native data acquisition under load is NOT_TESTED. Next integrate control-only
sockets and validate the native receiver at the previously qualified rate before
the bounded higher-load case described in the offline next-load plan.

## Native data/load checkpoint — 2026-12-04

Known-rate native acquisition PASS:5376 exact NIC payloads from seven sources,
zero kernel losses and matching generator/analyzer counters. The following higher
configured-rate case STOPPED:all seven generators sent4096, but each NIC received
28639/28672 (33 missing, identical missing sets on the three NICs). Native FPGA
analyzer7 received28492/28672 with180 sequence gaps. All received bytes were
correct; no CRC/content/foreign/duplicate/reorder errors or kernel socket drops.
This is not a higher-load PASS. KD09 and host policy/profile/management restoration
passed; all own leases released. Evidence:
`evidence/kd11-native-load-v1-20261204/stopped-review.json`.

The actual virtual clock periods are8..15ns, confirmed by the existing timing
report. The host planning assumption of common125MHz was incorrect; future native
capture admission now checks the actual lane duration plus100ms tail. Preserved
raw streams include sequence4096 from every source/NIC, so the recorded missing
frames are not merely an unobserved capture tail. No old result was overwritten.

The fabric has a16-byte shared datapath at125MHz and4KiB output buffers. A
microburst/output-queue hypothesis is being investigated; identical NIC loss alone
does not identify a shared-input fault. Next: bounded unchanged-RTL overflow/phase
reproduction, then compare buffer options only with actual evidence. No identical
hardware retry or loss-counter waiver.

## Queue-mechanism investigation — 2026-12-04

Actual production FIFO simulation with vendor XPM/UNISIM models passed16 cases.
The current4KiB queue drops8/14 frames for8ns output clocks and10/14 for15ns
output clocks under synthetic seven-frame fabric bursts; sixteenKiB passes14/14
for the identical stimuli. Paced controls pass for both capacities and phases.
Delivered payload/order and offered=delivered+data-only-overflow conservation
were independently checked. This establishes queue headroom behavior, not the
physical run's exact unknown launch phases or a validated hardware fix.
Evidence: `evidence/kd11-egress-microburst-v1-20261204/review.json`.

The native test of unchanged generator/ethernet-port/scheduler/MAC/FIFO components
also PASSED, with actual8..15ns virtual clock periods and8ns physical-port clocks.
All seven source frames were accepted without input errors. With simultaneous
launches the current4KiB configuration delivered3/7 frames on each monitored
output; each remaining4/7 was accounted for by a data-only egress-overflow pulse.
The16KiB variant delivered7/7 on all four outputs.30us-spaced launches delivered
7/7 for both configurations. An independent Python oracle validated every delivered
raw frame, including preamble, payload and FCS. Source sets differ between the
slow virtual sink and the three physical sinks, demonstrating destination-dependent
loss in this synthetic phase test. This is not a replay of the exact old hardware
phase schedule or a validated physical fix. Evidence:
`evidence/kd11-egress-fabric-v2-20261204/review.json`.
The initial benchmark port-type compile error remains preserved in v1.

An isolated one-parameter16KiB candidate patch is prepared under
`evidence/kd11-egress-buffer16-candidate-v1-20261204/`. Main RTL remains unchanged. The fully hash-pinned synthesis started on Dell only
after the complete native oracle passed; see the candidate pipeline.json.
Fresh native regression, synthesis/resources, CDC and implementation timing/skew/
integrity/bitstream qualification are required before any hardware trial.
No device access or hardware changes were made during this investigation.

## Historical qualification — 2026-11-20

The latest isolated candidate combines split 16/48-bit reject counters, reset-free
private scheduler selectors, and a word-masked reply snapshot. Both scheduler
variants passed the complete P11 simulation with independent byte/CRC checks:
nine data frames and three replies, completing at 202230 ns. This is functional
simulation, not a physical traffic or throughput result.

SYN19 (snapshot-mask validation) completed with 53988 LUTs, 89458 registers, 46 BRAM tiles and 64 DSPs.
The netlist preserves exactly the previous 2052 snapshot register bit indices.
All 2052 output LUTs implement stored data AND the corresponding publication
flag; all private stored reset pins are tied low. Seventy publication flags
preserve the public reset/dispatch/timeout behavior. The checker tests both
blocking and passing data, including six deliberately invalid controls.

V21 (selector change) completed and was refused: WNS -1.097 ns, TNS -93.143 ns,
250 setup/recovery violations, zero hold or pulse-width violations. CDC-10 remains
33 and CDC-11 remains six. Its exact census contains 132 recovery and 118 setup endpoints. Of the setup
endpoints, 102 originate in lane 0 run-ID qualification, 12 in decoder command
data and four in scheduler selector data inputs. No scheduler snapshot register
appears in this negative-path list. These are measured targets for the next
review; they are not waived.
V22 (selectors plus snapshot mask) also completed and was refused: WNS -0.932 ns,
TNS -73.603 ns, 187 setup/recovery endpoints, hold +0.045 ns with no hold or
pulse-width violations. The exact census contains 139 recovery and 48 setup endpoints. All 48 setup
endpoints run from captured command size bits to decoder reject-counter enables.
A separate period-threshold pipeline candidate passed all public decoder outputs
with unchanged latency; its complete packet/CRC integration test also passed at 202230 ns (nine data
frames and three replies). SYN21 passed retention of eight period flags and
136 threshold bits, storage/mask/reset-cone/resource checks and preflight21.
V24 completed with **zero ordinary setup, hold or pulse-width violations**.
It remains refused because of 121 recovery endpoints, WNS -0.941 ns. Of these,
94 are at native sync_reset input pairs; the other 27 are snapshot, mailbox and
reset-distribution inputs. Critical CDC counts remain CDC-10=33 and CDC-11=6.
The previous V20 was refused: WNS -1.442 ns, 146 recovery and 243 setup
violations. Its setup violations all originated from the reset request and ended
at scheduler selectors or snapshot registers. These findings motivated the two
changes; synthesis alone does not establish that routed timing is repaired.

An actual AMD XPM/UNISIM model test passed the basic two-stage reset/startup
comparison. The 16-case hold-chain test also passed for HOLD_MIN 0/3/7/13, two clock phases
and both initial request states. The actual VHDL candidate also passed all 16 cases with a shared VHDL/SV global
reset released between sampling edges. Same-edge asynchronous GSR release is
not deterministic cross-language equivalence evidence. Synthesis of the actual
VHDL wrapper in four independent clock domains also passed: eight macro FDPEs,
eight startup FDREs, 23 synchronous hold registers (five FDREs and 18 FDSEs),
and two unrelated data registers. All hold next-state equations, initialization,
clock/enable/reset connections and eight native false-path endpoints were checked.
This is synthesis and digital functional evidence, not full-system timing or MTBF.
The small synthesis check observed the vendor's automatic scoped constraint;
the reopened checkpoint also preserves both native false-path annotations while
the unrelated data path retains finite slack (+6.890 ns). No manual exception was
added. No custom synchronizer
has been given vendor metadata or a blanket timing exception.

The decoder-qualified ARM candidate passed a real-decoder comparison over 262
command variants, including all public analyzer outputs, nonzero counter clears,
a raw-DV race and reset cancellation in every decoder phase. Its full packet/CRC
test also passed: nine data frames and three replies, completing at 202230 ns.
SYN20 completed with 53359 LUTs and 89428 registers; the remaining BRAM/DSP
usage is unchanged. Independent review confirms 88 source-good reset cohorts
(5632 pins) depend on their own registered decoder ARM and no wide decoder
configuration fields. V23 has been submitted after the netlist/resource/CDC gates. V23 completed but remains refused: WNS -0.993 ns, 141 setup/recovery endpoints,
zero hold failures; exact endpoint classification is pending.

The initial Tcl name filter missed the generate-qualified decoder hierarchy; its
frozen script is retained. The authoritative independent checker handles that
hierarchy and Vivado FF/C startpoints, with a positive control and four refusals.

The next isolated trial runs the actual full-system P11 test in XSim, first with
the qualified baseline and then with the XPM reset wrapper. Exactly two source
files differ. Both must pass independent packet/CRC checks and produce identical
port streams before a new synthesis trial. This first replacement covers the
sync_reset input pairs; the other reset owners and CDC findings remain separate
work. The existing pinned private XSim runtime is reused. Hardware qualification follows only after those gates,
using the existing EKF/DIOT identity, leases and restoration procedure. The current
blocker is timing/CDC qualification, not lack of hardware access or the historical
SSD migration.

Evidence: [current qualification receipt](../evidence/kd11-current-qualification-20261120.json),
[SYN19 mask proof](../evidence/kd11-synthesis-v19-20261120/scheduler-mask-review.json),
[P11 protocol result](../evidence/kd11-scheduler-snapshot-protocol-v1-20261120/protocol-review.json).

Owner authorizes3physical SFP+8synthetic generator/analyzer ports, CPU disabled,
and explicitly removes prior fractional FPGA resource budgets for this diagnostic.
The full physical XC7A200T may be used. Physical capacities/timing/reset/CDC/DRC
and board pin/voltage requirements remain mandatory. No programming or hardware
access occurred in the initial offline checkpoint; retained physical image KD09.

Use canonical11-port mapping: virtual DIOT0..7 at switch indices0..7, existing
physical SFP0..2 at8..10. SFP3 remains excluded. CPU input is inactive and its
forwarding-mask bit clear. Proposed core width16bytes at125MHz accommodates
aggregate traffic better than the existing3-port W8 profile; implementation fit
and timing must be measured on Dell before physical admission.

Virtual generators inject raw8-bit Ethernet before each existing ethernet_port
preamble/MAC/CRC/FIFO path. Each emits7x55/D5, destination/source MAC, EtherType88B5,
KD11 magic/version/source/run/sequence/size and deterministic payload, then FCS
using upstream SatCat5crc_next. Python binascii.crc32 provides independent vectors.
Frame sizes withoutFCS60/512/1514B; finite1..1000000frames; unique nonzero runID,
nonzero destination; period >=size+24cycles preserves12byte IFG. Total configured
count*period <=2000000000local cycles. Reset defaults stopped; rising start edge
admits a latched command, held start does not repeat, invalid/busy start is counted.
Stop is intended to finish the current frame; abort/stop corner qualification is
still pending. Optional one-sequence CRC corruption tests ingress error handling.

Prototype files: rtl/virtual_traffic_pkg.vhd, rtl/virtual_packet_generator.vhd.
Initial Dell GHDL test checks3sizes, complete Python bytes/FCS, frame periods/IFG,
finite counts, intentional CRC corruption, invalidcount/heldstart rejection.
It does not qualify8-port integration, analyzer, stop corners, CDC, FPGA timing
or physical Ethernet/backplane/transceivers. Frozen sources and actual run log:
`evidence/kd11-generator-unit-v1-2026-11-04/`. GHDL ran under the shared Dell build
lock in isolated `/srv/nvme-fast-4/remote-builds/kd11-generator-unit-20261104-v1`.

Resource checker now has explicit `--diagnostic-full-device`: LUT134600,
registers269200, BRAM365tiles, DSP740; existing GTP/BUFG/PLL/MMCM capacities retained.
The default project budgets remain unchanged. Tests reject exceeding physical
capacity even in this owner-authorized diagnostic mode. No timing waiver.

Next authorized offline work: independent receive analyzer with complete-frame
commit/CRC/sequence/run/source/payload checks and error/drop accounting; tests for
corruption, gaps, duplicates/reorder, truncation and stalls. Then add8endpoint
instances with distinct clock domains, reset/CDC-safe control/snapshot transfers,
3SFP top integration and new telemetry/protocol. Prefer control frames over an
existing SFP to avoid inventing an unverified UART RX pin. All generators must
remain disabled until an explicit bounded start command. Exact command protocol
and clock plan are still to be implemented/qualified, not implied by this document.

New builds/simulations remain on Dell with existing shared buildlock. Reuse
current board-verified SFP pins/voltage/reference; do not apply the older unpinned
full11benchmark as a board bitstream. Hardware work needs existing EKF+DIOT local
and remote board leases, fresh identity and a bounded test/restoration wrapper.

### Analyzer unit qualification — 2026-11-04

`virtual_packet_analyzer.vhd` checks the raw Ethernet stream, including preamble,
FCS, header/source/run binding, length and deterministic payload. It commits
statistics only after frame termination and honors receiver stalls. The Dell
GHDL unit run passed 15 independent Python-vector cases (60/512/1514 bytes,
bad CRC, duplicate/reordered sequence, missing tail/gap, payload corruption,
truncation, bad preamble, wrong run/source/destination and foreign traffic).
Evidence: `evidence/kd11-analyzer-unit-v1-2026-11-04`.

Completion requires the configured count and final sequence for every enabled
source, with no bad/foreign/protocol frames. Sequence tracking is ordered-stream
qualification, not a full sequence bitmap for arbitrary reordered traffic.
Arm/disarm concurrency and deliberate producer handshake violations are not yet
qualified. Eight endpoint integration, control, telemetry, clock/reset CDC,
synthesis/route and physical tests remain pending. The shared Optiplex maintenance
window currently prevents new hardware sessions; offline integration can proceed.

### Eight endpoint bank

`rtl/virtual_port_bank.vhd` instantiates eight generators and eight analyzers,
with virtual source IDs 0..7. Each lane runs entirely on its supplied local
clock. Generator output is the switch ingress; analyzer input is switch egress.
The bank does not generate clocks or cross configuration/status between domains.
Its caller must supply coherent configuration/command CDC, coherent snapshots,
and synchronized reset release before physical integration.

Packed buses use ascending lanes in low-to-high slices. Per lane analyzer
counters occupy 832 bits: thirteen 64-bit words in this order: total, good,
bad, foreign, CRC, length, content, duplicates, reordered, gaps, protocol,
stalls, arm rejected. Source-good and source-last retain eleven source slots
per lane (64 and 32 bits per source). These are domain-local live signals,
not an atomic host-readable register interface.

The bank unit bench loops each lane back locally with distinct clocks (8..22ns
periods), source-specific destination/run/count, and checks reset OFF, finite
completion, all error counters, per-source counters and run identity. This
checks simultaneous endpoint wiring, not switch forwarding, CDC or PCS/PMA.

Eight-bank bench result: actual Dell GHDL PASS at 107746 ns, exit 0. All eight
local loopbacks completed; this does not exercise switch forwarding or CDC.

### Command CDC prototype

`virtual_command_mailbox.vhd` holds one complete payload at the source until
acknowledgment of destination valid/ready acceptance returns through a two-stage
synchronizer. Shared asynchronous reset cancels outstanding commands, with local
synchronized release. Configuration and opcode must be submitted as one payload;
no command encoding or endpoint application interface is defined yet. Physical
payload timing constraints/CDC review remain required. Its isolated Dell test
is queued behind the shared build lock, so this prototype is not yet qualified.
The bench covers 20 transfers, destination backpressure, duplicate detection,
and cancellation/recovery while the destination clock is stopped.

Command mailbox actual Dell GHDL PASS at 3865 ns: 20 coherent transfers,
backpressure, no duplicates, stopped destination clock reset and fresh recovery.
This is digital simulation; routed CDC/payload constraints remain pending.

### Lane-local command encoding

`virtual_port_control.vhd` consumes a 256-bit coherent command: opcode bits7:0
(1 START, 2 STOP, 3 ARM, 4 DISARM), run39:8, count71:40, period103:72,
bad-CRC sequence135:104, size151:136, destination199:152, source mask210:200;
bits255:211 must be zero. STOP/DISARM require all configuration bits zero.
START checks generator idle, finite count/period/product and frame parameters;
ARM checks analyzer idle/unarmed and nonzero source mask. Configuration is
registered with a one-cycle operation pulse; a recovery cycle separates command
acceptances. Accepted/rejected counters refer to local decoding, not completion
of traffic. The decoder and endpoint must share the lane clock/reset.
Actual isolated Dell GHDL PASS at157ns covers all opcodes, busy refusals,
reserved bits, invalid period, pulse separation and reset. Full mailbox/decoder/
endpoint composition, coherent telemetry, physical CDC constraints and switch
forwarding integration remain pending.

### Managed eight-lane composition

`virtual_ports_managed.vhd` connects eight SYS-to-lane command mailboxes,
local decoders, synchronized lane reset release and the endpoint bank. Reused
`diagnostic_snapshot` returns coherent lane-local telemetry to SYS. Snapshots
are atomic per lane; they do not imply simultaneous capture across eight lanes.
Callers pulse snapshot requests only when the corresponding busy flag is clear.

Each lane snapshot is 2240 bits: sent63:0, generator rejects127:64,
analyzer counters959:128, per-source good1663:960, per-source last2015:1664,
observed run2047:2016, accepted commands2111:2048, rejected commands2175:2112,
flags2179:2176 (complete/busy/armed/generator-busy), reserved2239:2180 zero.
Command mailbox readiness confirms delivery, not successful decoding; inspect
accepted/rejected counters in a subsequent snapshot. The decoder registers its
operation pulse, so endpoint application follows on the next lane edge.

Actual composed Dell GHDL test PASS at31781ns: all eight lanes receive SYS
ARM/START/DISARM commands, complete exact source/run/count local loopbacks,
return generation-tagged coherent snapshots and reset to OFF/zero telemetry.
The first run exposed stale observed-run configuration after reset; the analyzer
now clears run/count/mask/destination/size on reset. V1 failure and V2 successful
frozen sources/logs are retained under evidence/kd11-managed-unit-v{1,2}-2026-11-04.
Switch forwarding, physical CDC/payload constraints, implementation timing and
three-SFP top-level integration remain pending.

### Eleven-port fabric composition

`kd11_switch_system.vhd` connects managed virtual lanes0..7 and three raw SFP
interfaces8..10 to actual switch_system P11/W16/4KiB. Default mask0x7FF disables
CPU port11; CPU ingress is tied inactive. PCS/PMA, clock generation, board pins
and Ethernet command reception remain outside this module and unimplemented.
The first integration bench targets three broadcast frames from virtual source0
to analyzers1..7, distinct lane clocks, snapshot completion and reset cleanup.
It does not check the three raw SFP outputs or physical link behavior yet.
V1 failed elaboration due to VHDL93 clock expressions in the bench; V2 replaces
those with a signal and is running on Dell with native UNISIM memory models.
No forwarding PASS is claimed until the completion marker and exit are collected.
Frozen local RTL/adapters/bench/runner are in evidence/kd11-switch-integration-v2-
2026-11-04; upstream reference and tools are reused read-only from Dell's shared
project. The bounded runner waits1800s for the shared build lock and runs at most
1200s. Preserve any incomplete/failing result rather than increasing limits blindly.

P11 integration V2 result collected: exit0, completion marker and wrapper PASS
at131701ns, seven destination analyzers exact count/completion plus reset cleanup.
V3 extends the same bench with three raw SFP output monitors, each requiring
three full72-byte frames and comparing every byte against independent Python
binascii CRC vectors. `virtual_switch_vectors.py` reproduces those vectors.
V3 native-UNISIM simulation is still running; no raw SFP PASS claimed yet.
`collect_kd11_switch_result.py --sfp` requires exit0, both base completion markers
and the dedicated SFP marker, and refuses assertion/compiler/runtime errors.
This is raw-interface simulation, not PCS/PMA or a physical cable test.

V3 raw-output result collected: exit0, dedicated SFP byte-exact marker, completion
and wrapper PASS at131701ns. Nine raw output frames matched independent Python
preamble/header/payload/FCS vectors. This qualifies these simulated raw interfaces.

`kd11_switch_ingress_tb` now injects three Python-generated source8 frames into
raw SFP0 (switch index8). All eight virtual analyzers expect source8/run100;
SFP1/2 must each emit three byte-exact frames, and ingress SFP0 must emit none.
Generators remain OFF. This native UNISIM simulation is running in isolated
kd11-switch-ingress-20261104-v1; no ingress PASS until logs/exit are collected.
Use `collect_kd11_switch_result.py --ingress` for the strict result. Other two
physical ingress indices, FDB learned unicast and stalled outputs remain pending.

Raw SFP0 ingress V1 collected: exit0/strict ingress marker/completion/wrapper PASS
at134389ns. Eight virtual analyzers complete, six other-SFP egress frames match
all bytes, and ingress reflection is absent. The parameterized bench now covers
SFP_INDEX0..2 using source identities8..10 and separately generated Python frames.
All three cases run sequentially under one Dell build lock in isolated
kd11-switch-ingress-matrix-20261104-v1, bounded2400s total runtime. This matrix
is still running. Collect with `collect_kd11_switch_result.py --matrix`, which
requires each index marker and final matrix marker as well as error-free exit0.
The default bench remains index0. Physical PCS/PMA and cable coverage is absent.

Three-input matrix collected: strict collector PASS_SIMULATION_ONLY, exit0,
all source indices0/1/2 and final matrix marker present. Each case exercises
source identity8/9/10, eight virtual destinations, six byte-exact raw egress
frames and no ingress reflection. These are broadcast cases, not learned unicast.

`kd11_switch_stall_tb` adds staggered two-of-seven-cycle backpressure on every
raw SFP egress. It checks valid/data stability while stalled, advances reference
bytes only on acceptance, and requires actual stalls plus exact frame lengths
and counts on each port. Native UNISIM run kd11-switch-stalls-20261104-v1 is
running under the existing bounded Dell lock. No stall PASS is claimed yet.

Stalled raw outputs collected: strict `--stalls` PASS_SIMULATION_ONLY, exit0,
completion and wrapper markers at131701ns. Nine byte-exact frames survived
staggered stalls; every output exercised stalls with stable valid/data.

`kd11_switch_fdb_tb` first injects a source8 broadcast through raw SFP0 to learn
its MAC. It then starts source0 virtual traffic to that learned destination.
Only raw SFP0 may emit the three byte-exact unicast frames. Other raw outputs
must contain only the warmup broadcast, while virtual analyzers armed after
warmup must observe zero frames. Native UNISIM job kd11-switch-fdb-20261104-v1
is running; collect with strict `--fdb` before claiming learned forwarding PASS.
This initial test covers one learned destination, not FDB capacity/aging/moves.

Learned-FDB test collected: exit0/strict FDB marker/completion/wrapper PASS at
142285ns. Three source0 unicast frames reached only learned raw SFP0; no frames
leaked to the seven armed virtual destinations or other raw outputs after warmup.

Host `scripts/kd11_protocol.py` now encodes internal 256-bit commands and decodes
2240-bit per-lane snapshots. Byte serialization is least-significant-byte first;
this is an internal bus codec, not a defined Ethernet envelope. It validates
finite command bounds and snapshot length/reserved bits, preserves full64-bit
counters, and exposes source-specific counts/sequence, run and busy/completion.
Three unit tests cover independent RTL-bench command offsets, invalid bounds and
snapshot offsets/large counters. No network transport or hardware IO is present.
Next integration needs a bounded Ethernet control parser/reply transport and the
board-proven three-PCS top with clock/resource/timing/CDC qualification on Dell.

### Ethernet control receive prototype

`kd11_control_rx.vhd` receives raw Ethernet in one port clock domain. Fixed
control destination02:4b:44:31:31:01, EtherType88b6; 60-byte payload withoutFCS:
Ethernet header0..13, magicKDCT14..17, version1 at18, lane0..7 at19,
nonzero big-endian transaction20..23, internal command little-endian bytes24..55,
zero padding56..59. Exactly7x55/D5 +60payload +4FCS bytes are required.
Only a complete CRC-valid well-formed frame may create a pending request.
One request can wait for downstream ready; a new valid frame while pending is
counted/dropped. Host MAC is returned with the request; source must be nonzero
unicast. Irrelevant destination/EtherType traffic is ignored, not consumed from
the switch stream. Caller must decide control-frame filtering before integration.

Per-lane transaction IDs must strictly increase (no wrap); last admitted IDs reset
with shared reset. Duplicates/older IDs are refused; IDs from busy drops may be
retried. This is a single-host diagnostic replay rule, not authentication or
multi-host arbitration. Admission is not confirmation of command execution.
RX-to-SYS CDC, request demultiplexing, reply/snapshot Ethernet transmission and
end-to-end error reporting remain pending. No network send or board access added.

Actual Dell GHDL unit PASS at4829ns checks independent Python FCS, no early commit,
valid command fields, duplicate refusal, busy drop/retry, bad version/CRC and reset.
Raw-error, truncation/oversize and broader malformed coverage remain to be added.
Frozen source/vector/log/hash evidence: kd11-control-rx-v1-2026-11-04.

Control RX negative coverage expanded: actual Dell GHDL18-case PASS at12421ns,
exit0. In addition to valid/replay/busy/retry/version/CRC, independent vectors
exercise irrelevant destination, bad preamble, truncated FCS, oversized payload
with valid recomputed FCS, lane8, transaction0, nonzero padding, zero/multicast
host MAC, PHY raw_error, and an older transaction. All six classification counters
are checked after each complete frame; accepted count cannot change during it.
No RTL change was needed. Evidence kd11-control-rx-v2-2026-11-04 retains sources,
variable-length/error-bearing vectors, raw log and hashes. RX-to-SYS command
composition and reply transmission remain pending.

### Control request bridge composition

`kd11_control_bridge.vhd` combines the CRC-gated receiver, a339-bit coherent
RX-to-SYS mailbox (command256/lane3/transaction32/host48), and SYS command
selection for eight managed lanes. Exactly one lane receives valid; downstream
ready controls mailbox acceptance. SYS dispatch metadata is a delivery receipt,
not a successful decoder/execution acknowledgment. The six RX classification
counters are explicitly RX-domain live values and need coherent snapshot CDC
before any SYS readout. No raw stream filtering, reply generator or arbitration
with other command sources is supplied by this module.

The composition bench sends independent raw ARM/START/DISARM frames for lane4
through the RX clock, SYS clock and eight distinct lane clocks, then checks
three dispatched transactions, host/lane metadata, exact lane4 generated/analyzed
traffic and all other lanes unchanged. The Dell slot was busy at first attempt;
this test has not yet been qualified at this checkpoint.

Control-bridge composition collected: Dell exit0/PASS25485ns. Raw ARM/START/
DISARM delivered correct host/lane/transaction through RX->SYS->lane4; exactly
three frames generated/analyzed and no other lane modified. A time-zero numeric
conversion warning is retained in the raw log; no assertion failure occurred.

### Reply TX prototype

`kd11_control_tx.vhd` latches one reply with valid/ready. Raw output supports
backpressure and12cycle IFG. Payload312bytes: Ethernet header, EtherType88b6,
KDRP magic14..17/version1/lane, transaction20..23 big endian, status24,
reserved25..27 zero, generation28..31 big endian, snapshot32..311 in internal
least-significant-byte-first order. Source MAC is the control MAC. Destination
must be nonzero unicast and transaction nonzero. Entire payload is latched;
input changes cannot alter an active frame. Output contains preamble and FCS.
Status semantics, reply scheduling, SYS-to-TX CDC and egress arbitration remain
unimplemented. The transmitter does not infer endpoint execution success.

The isolated two-frame test compares324rawbytes per reply against Python CRC
vectors, with repeated output stalls, IFG, latch consistency, invalid host and
reset. Dell lock was busy; kd11-control-tx-20261104-v1 is queued bounded1800s.
No TX PASS is claimed before actual completion is collected.

Host protocol now builds full raw KDCT control frames and validates/decodes full
KDRP replies including CRC, header/version/reserved bits, lane/transaction and
snapshot layout. Optional expected transaction/lane checks reject mismatched
responses. Status remains an opaque byte, not interpreted as execution success.
Six unit tests PASS, including independent packet offsets, malformed CRC/header/
reserved snapshot data and correlation failures. Canonical command vectors
regenerate byte-exactly after moving the frame builder into kd11_protocol.py.
No sockets or network access are performed. RTL TX remains pending its Dell slot.

### SYS reply scheduler prototype

`kd11_reply_scheduler.vhd` permits one outstanding transaction. After dispatch it
waits for selected lane command-ready to go low then high (mailbox delivery),
requests a fresh snapshot only once snapshot-busy clears, and latches that lane's
completed generation/data. Reply valid and metadata remain stable until accepted.
Status0 means a snapshot is available; decode counters/flags to assess the command.
Status1 means the bounded SYS-cycle deadline expired; snapshot/generation are zero.
Timeout does not cancel a command that could still execute later. No automatic
retry is authorized by a timeout. Reset cancels scheduler state.

Integration must gate bridge dispatch AND command valid with scheduler-ready,
so a command cannot execute without reserving response capacity. This gate and
SYS-to-TX CDC are not implemented yet. The scheduler bench checks delivery ordering,
busy snapshot refusal, selected capture, stalled reply, timeout and reset; Dell
job kd11-reply-scheduler-20261104-v1 is queued behind the shared lock. TX's earlier
job is also still pending; neither receives a PASS claim from queued status.

TX and scheduler unit results collected: actualDell exit0/PASS6925ns and461ns.

### Composed Ethernet request/reply control plane

`kd11_control_plane.vhd` connects RX/SYS bridge, scheduler, a2363-bit coherent
SYS-to-TX reply mailbox and reply transmitter. Bridge command valid AND dispatch
are now gated by scheduler-ready, reserving response capacity before delivery.
The mailbox lets TX finish a previous latched reply while SYS prepares the next;
all accepted pending descriptors retain stable metadata until handshake.

Composed Dell GHDL PASS52400ns: three raw ARM/START/DISARM requests traverse RX,
SYS and distinct lane clocks, produce lane4 traffic and three raw Ethernet replies.
A separate host decoder validates every reply FCS, lane4/transaction1..3,
generation1..3, status0 and final sent3/good3/accepted3/rejected0/completion.
Other lanes remain unchanged. Frozen raw replies and decoded JSON are retained in
kd11-control-plane-v1-2026-11-04. Time-zero numeric warning is preserved; no
functional assertion failure occurred.

This composition has a dedicated raw TX interface. Packet-aware arbitration with
switch egress, control-frame filtering on ingress, PCS/clock/top integration,
routed CDC constraints and physical hardware remain pending. Direct callers must
not connect both control and switch TX drivers to a physical stream without an
arbiter. Status0 means fresh snapshot availability, not successful command action.

### Raw egress frame arbiter

`kd11_frame_arbiter.vhd` selects between two valid/ready raw-frame sources and
retains ownership until the selected source deasserts valid. At frame boundaries
it alternates preference and enforces at least12output idle cycles. Sources must
retain valid/data during stalls and must expose a valid-low frame boundary.
It cannot recover from a source that never ends its frame; reset aborts output.

Dell GHDL unit PASS1068ns: six complete frames from simultaneous sources, exact
byte order/count, no dual grants/interleaving, stalled output stability and IFG.
V1 timeout came from two source-process drivers in the bench; V2 uses statically
indexed source arrays and passes with unchanged arbiter RTL. Both are retained.
This unit uses short synthetic streams; composed full Ethernet reply/switch
frames, starvation bounds under sustained loads and reset-mid-frame remain to
be checked before connecting it to physical egress. Ingress control filtering
and PCS/clock/board-top integration are still pending.

Full-frame arbiter composition is now in `kd11_egress_frames_tb`: actual reply TX
contends with a stalled valid/ready source replaying independently generated raw
Ethernet data frames. Output capture must contain two324-byte replies and two
72-byte data frames, with stable stalls and at least12cycle IFG. Independent
`collect_kd11_egress.py` validates every data byte and reply CRC/header/transaction/
generation/zero-snapshot, plus exact per-source frame conservation. The data
source is a fixture, not actual switch_system egress in this bench. Dell shared
lock is busy; isolated kd11-egress-frames-20261104-v1 is queued1800s. No composed
full-frame PASS until raw capture and exit are collected and validated.

Full egress capture collected: Dell exit0/PASS9188ns plus independent host
collector PASS. Two actual324-byte replies and two fixture72-byte data frames
survive concurrent arbitration/stalls/IFG with exact bytes, CRC and conservation.

### Reserved-control-MAC ingress filter

`kd11_control_filter.vhd` delays raw data/valid/error through14register stages,
allowing the complete destination MAC to be classified before the first delayed
byte is visible. Frames addressed to02:4b:44:31:31:01 are withheld entirely,
regardless of EtherType/CRC. The unfiltered stream must feed the command receiver;
only the delayed filtered stream may feed the switch. Other normal Ethernet
frames pass with fixed latency and unchanged error sideband; there is no ready
or frame buffer. This is a reserved-address filter, not a CRC validator.

Dell GHDL unit PASS2949ns checks two reserved-MAC frames (one badCRC) hidden
without prefix leakage and two byte-exact data frames/error sidebands across
12cycle input IFG, exact dropped/forwarded counts and reset. V1 testbench invalid
identifier caused compile refusal; V2 changes only that identifier. Both retained.
Short runt/malformed preamble classifications and reset mid-frame remain pending;
this unit is not yet integrated with actual switch/PCS. Next compose filter,
control plane and arbiter with P11 fabric before board-clock/PCS implementation.

### Raw diagnostic system integration

`kd11_diagnostic_system.vhd` now connects actual P11 fabric/managed virtual ports,
reserved-MAC filter on SFP0 RX, unfiltered SFP0 control plane, and frame-aware
reply/data arbitration on SFP0 TX. SFP1/2 remain ordinary data interfaces. Only
SFP0 accepts control requests; the reserved control MAC is not a management
endpoint on other ports. RX/TX domain reset release is synchronized locally.
No PCS/PMA, board pins, clock generators or physical admission are supplied yet.

Native UNISIM job kd11-diagnostic-system-20261105-v1 is running: raw ARM lane5,
START lane4 broadcast3frames, DISARM lane5 commands on SFP0. All three raw egress
streams are captured; expected results are nine byte-exact data frames, three
CRC-valid correlated replies on SFP0 only, and final lane5 source4 good3/complete.
`collect_kd11_diagnostic.py` checks this independently after completion. Queued/
running state is not a PASS; source0 command framing must not leak to any output.
Next collect logs/exit and output sfp0/1/2 captures, then stress/reset controls
and board-proven PCS/top-clock integration before Dell implementation gates.

### Three-PCS board-top generation prototype

`gateware/kd11_diagnostic.py` generates the three-SFP PCS/PMA/ref125/startup path
using the same component wiring as the existing panel diagnostic, then connects
kd11_diagnostic_system. Two additional PLLE2_BASE blocks use1GHz VCO and four
outputs each (divisors8..15), giving eight lane clocks125..66.667MHz. Each uses
four output BUFGs plus a feedback BUFG. Fabric reset includes startup and either
virtual PLL unlock; local reset-release logic remains in the VHDL domain wrappers.
UART uses the existing three-link telemetry only, not the old three-port counter
poller. No new board pins or unverified UART RX are introduced.

Pinned local Migen environment generated Verilog and a clock manifest successfully.
Frozen artifact/source hashes are in kd11-board-top-generation-v1-20261105.
This is structural generation only: PLL legality, placement, generated clocks,
reset/CDC cones, global buffer capacity, resource retention and full timing remain
unvalidated. Board-proven pin constraints have not yet been applied to this top.
Do not program it. Wait for raw composition simulation and then use new unique
Dell synthesis/implementation jobs through dell-build-slot (no outer flock).

Raw diagnostic V1 reached native completion at202230ns/exit0, but independent
collector REFUSED: capture files were empty because the runner terminates idle
simulation on its marker while VHDL text files remained open/buffered. No composed
raw-system qualification is claimed from this run. V2 bench opens/appends/closes
on each completed frame so capture survives normal runner termination; unchanged
DUT sources are rerunning in kd11-diagnostic-system-20261105-v2. Empty-capture
negative control confirms refusal. Preserve V1 failure evidence.

`synthesize_kd11.tcl` prepares isolated top synthesis/reporting (no bitstream).
Do not launch before V2 capture validation. Use Dell dell-build-slot directly,
without an outer legacy flock; keep maxThreads4 and full-device resource policy.
Placement, generated-clock constraints and CDC/timing qualification remain later.

Raw diagnostic V2 independent capture validation PASS: actual native UNISIM
exit0/completion at202230ns plus nine byte-exact data frames, three independently
CRC-validated correlated replies and final analyzer good3/complete. V1 remains
REFUSED for empty capture; V2 closes files per frame. Captures/results retained.

Top synthesis now submitted in unique Dell job
/srv/nvme-fast-1/vivado-work/kd11-synth-20261105-v1, using dell-build-slot directly
(no outer flock), maxThreads4, queue bound1800s/runtime3600s. Frozen local input
set build/kd11-synth-source-v1 includes generated top, RTL/adapters and copied
upstream common/Xilinx sources; SHA256 manifest retained in kd11-synthesis-v1-
20261105. No source edits in active job. Synthesis only, no bitstream/route/HW.
Next inspect exit, synthesis completion marker, retained hierarchy/resources and
DRC before applying board-pin/generated-clock/CDC constraints and implementation.

Synthesis collected: exit0/completion marker, 50928LUT/83604FF/46BRAM/64DSP,
3GTP/29BUFG/8PLL. Explicit full-device checker PASS; hierarchical report retains
all eight generators and analyzers. This is synthesis retention/capacity only.
Synthesis DRC includes unconstrained IO/GT LOC and pipeline advisories; no physical
admission follows. Reports/resource/retention checks retained in synthesis evidence.

`implement_kd11.tcl` applies existing three-SFP pins/GT/refclock/UART voltage
constraints, original Gray-pointer bounds, and additional coherent mailbox bundle
max-delay5ns/skew4ns (including PLL-related lane clocks). No blanket async groups
or new false paths are used. Missing Gray/bundle endpoints cause refusal.
New unique Dell kd11-implementation-20261105-v1 is submitted via three-slot launcher,
queue1800s/runtime7200s, maxThreads4, no bitstream. Next inspect actual place/route,
DRC, timing, clock utilization and CDC reports; completion alone is not signoff.

Implementation V1 completed/exit0, but qualification REFUSED: routed WNS-3.242ns,
TNS-7233.826ns (9413 setup endpoints), WHS-0.215ns (28 hold endpoints). The worst
setup path is lane0 command mailbox data -> decoder accepted-counter CE through
unregistered count*period validation (20logic levels,2DSP). SYS snapshot selection
also fails (-0.509ns; high-fanout selected-index to2240-bit reply snapshot mux).
Related virtual-clock Gray synchronizer paths have hold failures; do not hide
these with async groups or false paths. Explicit mailbox18bundle maxdelay/skew
constraints were retained; bus-skew report has no VIOLATED markers.

Routed DRC has no Critical Warning/Error in its summary, but DSP pipeline warnings
and one unroutable-load warning remain. CDC report contains27 combinational-before-
synchronizer and6 launch-fanout critical findings requiring reset/CDC path review.
Raw reports and machine-readable failing-path classification are retained.
Next fix bounded-validation pipelining, snapshot selection fanout, then revisit
hold/reset/CDC cones and rerun unit/composed tests plus unique Dell synthesis/route.
Do not create/program a bitstream from this checkpoint.

### Command validation pipeline timing fix — 2026-11-06

The lane decoder now captures the command with four registered16x16 partial
products, then registered partial sums and total before validation/operation pulse.
The finite count/period/product/source/busy rules are unchanged. New boundary tests
admit count1000000*period2000 exactly, refuse period2001 and high-half product
operands, and mutate command inputs after capture to check coherent latching.
Dell unit PASS493ns. Managed lane mailbox acknowledgment now waits for the decoder
to finish validation and its recovery cycle, avoiding a fresh snapshot racing
an operation after increased decode latency. This is delivery/application, not
success: rejected-count and generator/analyzer flags remain authoritative.

Composed request/reply regression Dell PASS52400ns and independent reply decoding
verify three transactions/generations and final good3/complete. Evidence under
kd11-control{,-plane}-pipeline-v1-20261106. No timing closure claimed before new
synthesis/route; generator's independent bound validation, snapshot mux fanout and
Gray/reset CDC/hold findings still require followup. No constraint relaxation.

### Snapshot selection fanout change — 2026-11-06

The scheduler captures70local8-bit one-hot lane selectors on dispatch, one for
each32-bit snapshot word. Physical selector copies use DONT_TOUCH to prevent
merging back into a common high-fanout select register; each bit selects only
its local32-bit source word. Snapshot capture/response/status semantics are
unchanged. This trades560FF for localized selection; actual post-route benefit
and retention must be measured, not inferred. No timing exception was added.
Unit bench extends ordering/timeout/reset/stalled-reply tests to check every
word/generation/lane for all eight sources. Dell returned busy75; isolated job
kd11-snapshot-select-20261106-v1 is queued with1800s bound through slot launcher,
not a legacy outer flock. No simulation or timing PASS claimed yet.

All-lane word-selector unit collected: actualDell exit0/PASS917ns. Every70word
payload and generation from each of eight lanes matches the selected source;
ordering/timeout/reset/response hold tests remain passing. No physical timing
benefit is inferred from this functional result.

Two frozen regressions submitted through three-slot launcher: control-plane-select-
20261106-v1 (actual request/reply path with pipelined decoder/application ACK and
local selectors), and diagnostic-system-20261106-v3 (native P11/filter/arbiter/full
three-SFP raw capture). Jobs bounded1800s queue; slot capacity currently busy.
Next collect actual results and independent host decode before new top synthesis/
route; timing/hold/reset CDC gate remains REFUSED from implementationV1.

Both post-fix regressions collected independently: control-plane-select exit0 /
GHDL52400ns with three validated reply CRC/transaction/generation records and
final good3/complete; native diagnosticV3 exit0 /202230ns with nine exact data
frames, three validated replies and final analyzer5 source4 good3/complete.
No control leaks or frame loss observed in these bounded cases.

New isolated synthesis kd11-synth-20261106-v2 submitted via3slots (queue1800s,
runtime3600s, maxThreads4, no outer flock), frozen source hashes retained in
kd11-synthesis-v2-20261106. It combines pipelined command bounds, application-
completion acknowledgment and localized snapshot selectors. Generated PCS/clock
top and physical resource policy are unchanged. Next measure selector register
retention and resource changes, then reroute with existing constraints. Prior
routed timing/hold/CDC findings remain REFUSED until measured corrections pass.

SynthesisV2 collected: exit0/marker, all eight generator/analyzer hierarchies
retained and full-device limits PASS. Resources55832LUT/87547FF/46BRAM/64DSP,
3GTP/29BUFG/8PLL. VersusV1: +4904LUT/+3943FF, same BRAM/DSP/clocks. No routed
performance improvement follows from resource or functional tests alone.

Second implementation kd11-implementation-20261106-v2 submitted using the same
board/timing/CDC constraints as V1. Added a structural admission check requiring
exactly560 retained word-select flip-flops before implementation, with names
recorded in selector-retention.txt. Missing/merged copies cause explicit refusal.
Unique frozen script/checkpoint, three-slot launcher, no outer flock, bounded
queue/runtime unchanged, no bitstream. Next collect retention, route timing and
CDC/hold/DRC reports and compare failing paths toV1 without loosening constraints.

ImplementationV2 router finished and final reports/checkpoint are being written.
The reported timing is already REFUSED: WNS-3.581/TNS-8762.066 (9964setup),
WHS-0.247 (21hold). All560local selector bits retained. This is not an improvement
in overall closure: the worst remaining paths are now generator finite-budget
validation (lane1-3.581ns/lane0-3.504ns), plus snapshot source reset->wide held
register recovery (-3.013ns) and other reset/Gray issues. Do not remove the
independent generator bound check or false-path reset/hold findings to gain PASS.

`collect_kd11_implementation.py` strictly requires completed exit0/reports/marker
and reports independent timing/hold/pulse/CDC/DRC/skew/resource gates; reproduces
V1 refusal. V2 report snapshot/failing-paths.json retained while final job finishes.
Next collect final state, then pipeline generator admission and qualify reset
fanout/release changes with functional/reset tests before new implementation.

### Generator budget-admission pipeline — 2026-11-06

Generator retains its independent finite-budget validation, now with four16x16
registered partial products, registered partial sums/total and final admission
check. Basic invalid configuration is rejected without emission; valid basic
configuration keeps busy high during the added validation phases, but raw valid
remains low until the full product bound passes. Stop during admission cancels
without output. Rejections occurring concurrently are accumulated explicitly.
After admission the frame bytes, FCS, IFG and start-to-start periods are unchanged;
first-frame latency increases by three lane cycles.

Dell generator unit PASS41701ns: independent Python FCS for60/512/1514bytes,
periods/counts/badCRC/heldstart, over-budget refusal and admission-stop/noemission.
Composed command/reply regression PASS52400ns plus independent host CRC/generation/
finalgood3complete. No timing benefit claimed until new synthesis/route. Snapshot
held-register reset recovery/fanout and Gray hold/reset findings remain unresolved.

### Optional private snapshot-storage reset removal — 2026-11-06

`diagnostic_snapshot` adds RESET_HELD (defaulttrue, preserves existing behavior).
KD11's2240-bit lane snapshots opt into false: private held payload storage is
clock-enabled on the same request capture as acknowledgment, without asynchronous
reset. Request/ack synchronizers, pending/fresh, visible data, generation and
completion still reset as before. Old held bits may physically remain after
reset but cannot be a valid result: a new request captures new source data before
acknowledgment returns. This is invalidation, not data erasure/zeroization.

Dedicated wide test runs default and resetless-storage instances side by side,
checks stopped source/destination reset visibility, cancellation of an in-flight
transfer and fresh coherent generation/data after resume. Dell capacity returned75;
kd11-snapshot-reset-20261106-v1 queued bounded1800s. No functional/timing PASS
claimed yet. Next collect test, then composed regression/full native/synthesis/
route. Other wide reset cones and Gray hold/CDC findings remain pending.

Snapshot reset-mode test collected: actualDell exit0/PASS806ns, both default and
RESET_HELDfalse modes coherent2240bits, immediate public invalidation with stopped
clocks, no stale completion and fresh generation after cancelled transfer.
Composed control-plane reset regression exit0/PASS52400ns plus independent reply
CRC/correlation/generation1..3 and final good3/complete. No new timing PASS claimed.

Full native P11 diagnosticV4 (both generator admission pipeline and reset change)
submitted through three slots, frozen sources and bounded runner. Next collect
all captures and strict host validation, then synthesize/route these changes.
ImplementationV2 final exit0/marker now collected; strict comparison still REFUSED
for setup/hold/critical CDC (final-review.json), confirming previous reported values.

Native diagnosticV4 collected: actualDell exit0/UNISIM completion202230ns and
independent collector PASS (nine byte-exact data frames, three CRC/correlated
replies, final analyzer5 source4 good3/complete). Both generator admission and
optional private-held reset changes are present in this frozen regression.

Third synthesis kd11-synth-20261106-v3 submitted through3slots/maxThreads4,
queue1800s/runtime3600s/no outer flock, same generated threePCS/eight-clock top.
Frozen source SHA256 manifest includes current RTL and unchanged upstream copies.
Next collect synthesis reports/retention/resources then reroute same constraints,
checking generator setup and held-register recovery improvements explicitly.
Prior physical setup/hold/criticalCDC failures remain blocking; no bitstream/HW.

SynthesisV3 collected: exit0/marker, all eight generator/analyzer hierarchies
retained, physical resources PASS55820LUT/88835FF/46BRAM/64DSP/29BUFG/8PLL.
No physical timing/reset recovery improvement is inferred until implementation.

Third route kd11-implementation-20261106-v3 submitted with unchanged board/timing/
CDC limits. Structural checks retain560word-selectorFF and require at least8000
private lane-snapshot held FF with no asynchronous-reset primitive. This is a
retention/reset-cone guard, not an assertion that private storage is erased.
Audit names/types recorded in private-held-reset.txt; mismatch refuses before
placement. Unique frozen scripts,3slot/maxThreads4/no outer flock/no bitstream.
Next collect audits, exit, route timing/recovery/hold/CDC and compare earlier paths.

ImplementationV3 structural audits collected:560local selector FF and16416private
lane-snapshot held FF retained, zero asynchronous-reset primitives on those held
bits. This proves the intended structural reset-cone change only; routing is
still active, and no final timing result is claimed.

`review_kd11_cdc_paths.py` classifies every critical CDC detail and checks its
count against the report summary. On V2, all33 findings are accounted for:
27combinational-before-synchronizer paths target async reset PRE/CLR endpoints;
6launch-fanout paths originate in link_tx status and reach multiple synchronizers.
Categories are review tasks, not waivers. Reset assert/release recovery/fanout
still needs routed evidence; duplicate link-status synchronization needs proof
that observation cannot reconverge into admission/datapath decisions. No CDC
exception or route constraint was changed during this classification.

ImplementationV3 completed/exit0, but REFUSED: WNS-0.999/TNS-4571.217,
WHS-0.227 with critical CDC still33. Worst delay improved2.582ns versusV2 but
setup/hold/recovery remain. Independent review also found incomplete constraint
coverage: VHDL generate scope renamed snapshot held registers to
retained_storage.held_reg, so the old regexp silently matched only10of18bundles.
All eight wide snapshots lost explicit5ns/4ns limits. V3 is not a complete
same-constraint timing comparison and remains refused for that additional reason.

`kd11_mailbox_names.tcl` supports plain and generate-qualified names and refuses
unknown names. Implementation now requires exactly18groups; collector also checks
that marker. Tcl regression covers old/new/reset-mode names and unknown refusal.
RouteV4 submitted using the same immutable synthV3 checkpoint, original5ns/4ns
bounds restored for all groups, unchanged pins/clocks and no false-path waiver.
No bitstream/HW. Next collect18group audit plus final timing/CDC/hold reports.

RouteV4 explicitly refused before placement (exit1): held-register name search
also selected a combinational LUT named retained_storage.held_reg[2179]_i_10.
The strict parser rejected it rather than silently omitting it. V5 keeps the same
synthV3 checkpoint and physical bounds but restricts register selection to FD*
sequential cells. Exactly18mailbox groups and known-name parsing remain mandatory.
A mailbox-bounds.txt audit now records each group/source-bit/endpoint count and
5ns/4ns bounds. V5 is submitted; no route or coverage PASS until actual audit.
No relaxation of timing/CDC requirements, no RTL source changes and no bitstream.

V5 actual bounds audit collected and independently PASS: all exact18expected
owners, positive source/endpoints and unchanged5ns/4ns bounds. Total20971source
bits/21037endpoints are bounded, including all eight2052-bit retained snapshot
payloads. Routing remains active; this is constraint coverage only.

`audit_kd11_mailbox_bounds.py` rejects missing/duplicate/unknown owner, empty
sources/endpoints or modified limits. Four negative controls PASS. Use
`collect_kd11_implementation.py --require-bounds-audit` for V5 final review;
legacy comparisons may omit that flag because earlier jobs lacked the audit file.
No critical CDC or timing finding is waived by successful coverage verification.

RouteV5 collected: exit0/completion plus strict exact-owner bounds audit, but
REFUSED WNS-1.169/TNS-410.048/1564setup, WHS-0.254/20hold and criticalCDC33.
Full restored bounds reduce total setup debt versusV2; no timing admission.
Remaining paths include reset recovery, Gray-pointer first-stage crossings,
analyzer source/header payload arithmetic, source-gap count and receiver checks.
Resources/DRC summary/bus-skew pass their report gates; CDC remains unqualified.

Byte-pattern arithmetic now explicitly uses8-bit modulo operations (index*17+
source*31+runLow+sequenceLow) instead of unconstrained natural arithmetic before
modulo. Analyzer source variable is range0..10 with guarded out-of-range clamp.
ActualDell generator Python-vector/budget tests PASS41701ns; analyzer15case
Python-frame/error/stall/no-early-commit tests PASS84944ns. Output format unchanged.
This RTL change is not yet composed/regenerated/synthesized; no timing benefit
claimed. Reset/Gray physical constraints remain unchanged and unresolved.

Source255 negative coverage added with independently recomputed Python FCS;
analyzer16case Dell PASS85832ns, no range fault and correct bad/content counters.
Full native diagnosticV5 with narrow arithmetic is submitted through3slots,
awaiting capture/host validation before new synthesis.

Review of Gray bounds: base cdc_constraints.tcl sets5ns between different primary
clock roots and4ns skew on every Gray bus. Virtual PLL clocks share the SYS root,
so their Gray first-stage crossings did not receive the explicit5ns physical
budget. `kd11_gray_bounds.tcl` is PREPARED ONLY, not active in a qualified job:
it targets the exact reviewed Gray groups, applies5ns/4ns to each regardless of
primary-root relationship, audits source periods and refuses if5ns is not shorter
than the source period. No min-delay/hold exceptions or false paths are added.
It needs actual Vivado preflight/coverage review before integration; reset
recovery and hold remain unresolved. This is not a timing-closure assertion.

Native diagnosticV5 collected: exit0/UNISIM completion202230ns plus independent
nine-data/three-reply bytes/CRC/correlation/final analyzer qualification PASS.
This includes narrow byte arithmetic and guarded source indexing.

Isolated Gray preflight kd11-gray-preflight-20261106-v1 submitted on synthV3:
loads existing pin/clock/mailbox constraints, applies candidate per-Gray bounds,
checks each source period>5ns and actual timing-path requirement5ns, writes group
coverage/clock audit, then exits without placement/routing/bitstream. No preflight
PASS before collected reports. Fourth source-frozen synthesis kd11-synth-20261106-v4
also submitted for current narrow-arithmetic RTL. Both use three-slot launcher,
no outer flock, bounded queues/runtime. Next collect both results before new route;
reset recovery/hold and criticalCDC remain unresolved.

Gray preflight collected exit0/marker: all47exact groups/source clocks found,
source periods>=8ns, applied max-delay5ns/skew4ns and actual timing-path
requirements5ns verified independently. This qualifies constraint application,
not routed slack or metastability/hold/reset signoff.

SynthesisV4 collected: exit0/marker/all8generators+analyzers retained, resources
PASS57394LUT/88717FF/46BRAM/64DSP/29BUFG/8PLL. New route
kd11-implementation-20261107-v6 submitted on immutable synthV4 checkpoint.
It checks exact47Gray group names against preflight plus18mailbox groups and
existing reset/selector audits. Gray bounds now include related virtual clocks.
No false paths, hold/min-delay exceptions, pin changes or bitstream added.
Next inspect actual audits and routed timing/hold/reset recovery/criticalCDC.

V6 actual pre-route audits independently PASS: all47Gray and18mailbox owners,
positive source/endpoints, Gray minimum source periods>5ns, original5ns/4ns
limits. New Gray audit rejects missing/duplicate group, relaxed delay, insufficient
source period and empty endpoints (five negative controls PASS). Final collector
adds --require-gray-bounds; V6 review must use it together with
--require-bounds-audit. These flags prove applied coverage only; no timing/CDC
waiver or hardware admission. Routing remains active at this checkpoint.

ImplementationV6 final strict review REFUSED: WNS-0.925/TNS-294.208/1402setup,
WHS+0.034/zero hold failures, pulse/skew/resources/DRC summary clear, criticalCDC33.
Both exact47Gray/18mailbox audits passed. Hold closure is observed, not waived.
Remaining worst paths are reset recovery; representative setup paths also include
first control synchronizer D inputs and shorter analyzer checks.

Prepared isolated `kd11_control_cdc_bounds.tcl` preflight: targets only reviewed
req_sync[0]/ack_sync[0]/D0 control-stage FD cells with ASYNC_REG, excludes Gray
already bounded and all reset pins/second stages. Checks source period>5ns and
actual max-delay requirement5ns, writing every endpoint. No min-delay/hold/reset
exception/false-path is introduced. New Vivado job kd11-control-cdc-preflight-
20261107-v1 checks application only on synthV4, no placement/routing/bitstream.
It is not yet qualified or active in a routed candidate; reset recovery remains
unresolved. Next collect preflight and review endpoint inventory before adoption.

Control synchronizer preflightV1 refused before applying candidate bounds at the
ASYNC_REG check. The check compared property text only toTRUE. V2 records every
actual property value and validates it using Tcl's strict boolean parser, accepting
true representations such as1/TRUE while still refusing0/FALSE/empty/unknown.
Tcl truth/false/unknown regression PASS. No RTL, reset/hold constraint or endpoint
scope changed; actualV2 Vivado outcome is pending. A genuinely absent property
must still cause refusal and source/retention investigation, never be ignored.
Both attempts are isolated and V1 refusal/log retained.

Control preflightV2 established actual ASYNC_REG property value1, then refused a
D0 synchronizer with no dynamic fanin (admin/gen1.u_rd, management read request).
This is not yet an excluded path: V3 now requires netlist driver-cell proof that
every static driver is GND/VCC and records those cells separately. Missing or
nonconstant/unrecognized drivers remain fatal. Dynamic candidates still require
ASYNC_REG, valid source clocks/period and actual5ns requirement checks. No reset
pins/hold exceptions/source RTL changed. Isolated V3 submitted; await actual
constant inventory and bounded dynamic endpoint audit before any routed adoption.

### KD11 2026-11-07 control CDC preflight V3 timeout / V4 batching

V3 exited124 at600s: 330 dynamic first stages inventoried, 151 static
stages each proven GND or VCC; dynamic timing audit truncated and REFUSED.
Candidate now applies all unchanged5ns datapath bounds before one update_timing,
then verifies every actual requirement. Frozen V4 submitted through Dell build
slot with same600s limit; no route/bitstream/HW, no reset/hold exceptions.
Next collect V4 complete endpoint coverage before considering routed adoption.
Maintenance hold remains; existing physical image unchanged.

### KD11 2026-11-07 control preflight V4 PASS / route V7 submitted

Batched V4 exits0 and completes all330 unique dynamic first-stage checks:
actual REQUIREMENT5ns each, source periods>5ns. Separate151 static stages
have GND/VCC driver proof. Exact dynamic inventory frozen in V4 evidence.
This is preflight qualification only, not routed timing/CDC/HW signoff.
Isolated V7 route submitted on Dell through shared build slots, same SYNV4
checkpoint and V6 Gray/mailbox bounds plus qualified control5ns bounds.
No reset-pin/hold exceptions, no false paths, no RTL/pin changes or bitstream.
Next collect route setup/hold/skew/CDC/DRC and explicitly retain refusal if
reset recovery, setup or critical CDC gates fail. HW maintenance hold remains.

### KD11 2026-11-07 route V7 REFUSED / reset topology next

V7exit0 routed; strict review REFUSED:WNS-1.109ns/TNS-243.510ns,419
setup endpoints (V6:1402), WHS+0.027ns/zero hold failures; skew/resource/
blockingDRC clear. CriticalCDC remains27CDC10reset+6CDC11linkstatus.
Worst reported path globalreset→g[5].atx/D0 CLR recovery; ordinarysetup
examples globalreset→SYSscheduler selector R(-0.253ns) and lane0generator
rejectcounter(-0.010ns). Examples are not exhaustive419endpointcoverage.
Globalreset feeds ar/atx asyncCLR while port/FIFO resetrelease is nested;
nextsafe inventory producer/destination/reset ownership and stoppedclock
model beforeRTLchanges. No reset/hold waivers or newrouteblindretry.
All raw reports/review/classification retained; noHW, maintenancehold retained.

### KD11 2026-11-07 isolated reset contract PASS, physical refusal retained

Exact current sync_reset entity/architecture extracted with IEEE context only.
Dell GHDL matrix HOLD_MIN0/1/7 exit0, all3 completion markers: asynchronous
assertion/subcycle pulses and genuine stoppedclock50ns hold/restart release.
No completeFIFO/admin topology/metastability/recovery/removal proof.
Source review confirms ar/atx globalrst asyncCLR; FIFO reset_a=reset_p OR
outputclock watchdog then separateinput/output sync_reset. Nextsafe topology
test with independentclockstops/watchdog/admin transitions beforeRTLchange.
V7 remainsREFUSED/no newroute/HW; maintenancehold retained.
Evidence evidence/kd11-reset-contract-v1-20261107/result.json.

### KD11 2026-11-07 structural reset topology model PASS

Dellslot1/GHDL exit0 completion2464100ps: exact sync_reset units connected
as portrelease→FIFO(resetORinjectedwatchdog)→separateinput/outputrelease.
Live release, upstreamclockstop, outputclockstop, bothstop/subcycleassertion
and independentrestart PASS. This is structuralmodel only: no actualFIFO
datapath/watchdogcounter/adminsync, no physicalCDC or recovery/removalproof.
V7refusal unchanged. Nextsafe add actualadminsync/nativeFIFO test integration
and review resetownership before candidateRTL changes; no timingexceptions.
NoHW/leases/program/reset; existingmaintenancehold retained.
Evidence evidence/kd11-reset-topology-model-v1-20261107/result.json.

### KD11 2026-11-07 native FIFO/admin reset functional PASS

Dellslot/GHDL actualUNISIM adapterfifo_packet+sync_buffer+sync_reset test
exit0/completion6912ns. Harness8ns/14ns clocks, portreset OR admindisabled
feedsFIFO. Three freshonebyteA5 packets exactlyonce, two queued3C stale
packets discarded: adminresetwithreaderstopped and globalresetwithwriter
stopped; destinationreset remainsasserted until requiredclockrestart.
Not fullswitch_system/wdogtimeout/metastability/recovery-removal qualification.
V7timing/CDC REFUSED retained; nohardware/maintenancehold unchanged.
Nextsafe resetownership RTLcandidate scopedto KD11 and stoppedclockregression
plus implementation proof; no resetexceptions or blindroute retry.
Evidence evidence/kd11-native-reset-v1-20261107/result.json; sourcehashes retained.

### KD11 2026-11-07 local admin reset candidate / native PASS, full pending

switch_system LOCAL_ADMIN_RESET defaultfalse preserves otherconfigurations;
KD11true inserts separateRX/TX sync_reset release beforeadminCLR. Assertion
remainsasync; adds22releasechains beforeoptimization. NativeFIFO/admin harness
usinglocalrelease PASS; fullP11actualUNISIM diagnostic running on Dell isolated
job kd11-local-admin-reset-20261107-v1. No newtimingexception/pin/HW changes.
New releasechains still require recovery/removal/CDC review; this is candidate
not timingclosure. Next collect fullcompletion/captures then strictbyteCRC
review before newsynthesis/route. V7REFUSED remainslatestphysicalimplementation.
NoHW/leases/reset/program; maintenancehold retained.

### KD11 2026-11-07 local admin release full simulation PASS / SYNV5 submitted

ActualUNISIM fullP11 completion202230ns/exit0 plus native reset testPASS.
Independent decoder exact9data/3reply frames, CRC/payload/finalanalyzerstate
PASS. GHDL librarysource paths confirm changed switch_system/KD11 RTL used.
Isolated Dell kd11-synth-20261107-v5 submittedsharedslot, SYNV4frozenbaseline
excludinggeneratedevidence plus onlytwoRTLoverrides; overrideSHAverified.
No route/bitstream/HW. Next collect retention/resources and qualify newnetlist
constraints before anyimplementation. Newlocalreset chains notphysically
qualified; V7timing/CDC REFUSED remains. Maintenancehold retained.

### KD11 2026-11-07 SYNV5 PASS / newnetlist preflight pending

SYNV5exit0/completion,57392LUT/88908FF/46BRAM/64DSP/29BUFG/8PLL/3GTP
physicalcapsPASS; exact8generator+8analyzer hierarchyretained. Notimplemented
orCDC/reset/timingqualification. Isolated controlCDCpreflightV5 submitted
usingthisnewDCP andpreviousqualifiedbounds withoutchanges; selector/private
held/Gray/mailbox/control audits mustpass before routing. Nextsafe collect
actualendpointcoverage/staticdriverproof thenrouteonlyifcomplete. Newrelease
chains themselvesremainunqualified; V7REFUSEDlatestroute. NoHW/maintenancehold.
Evidence evidence/kd11-synthesis-v5-20261107/{result,retention-review}.json.

### KD11 2026-11-07 SYNV5 preflight coverage delta / routing withheld

PreflightV5exit0/completion:all328dynamicactual5ns,150static stages,47Gray
and18mailboxauditsPASS. PriorSYNV4had330dynamic/151static;4diagnosticreq
firststagenamesremoved,2added. Not accepted as equivalent bycount alone.
Isolated kd11-sync-inventory-20261107-v1 submittedthroughDellslot toinspect
actualfirst/secondstageDdrivers/fanoutandprimitive identity. Nextsafe collect
netlistmerge/staticproof beforefreezingnewinventory/routing. NoRTL/constraint
waiver/route/HW; maintenancehold retained. V7REFUSED latestimplementation.

### KD11 2026-11-07 diagnostic sync partition delta explained, PTP merge pending

NetlistinventoryV1exit0:fourdynamicremoved diagnosticreqstages retainedFDCE
withGND Ddriver(nowstatic audit); twoadded retainedFDCE drivenreq_reg/Q
(nowdynamic5ns). Fullunioncomparison reveals3previousstatic u_ptp_rx_err/D0
instancesabsent(SYSstats6/7/11), not dynamiccoverage loss. Stillnot waived:
newisolatedinventoryV2 queriesleafdrivers/loads+netsegments forPTPerror
merges. Nextexaminemapping/sourceconstantproof before routing. NoRTLchange/
route/HW/resetexceptions. V7REFUSED/maintenancehold retained.

### KD11 2026-11-07 PTP inventory V2 query refusal / V3 corrected

V2exit1 Tcl get_nets -of_objects wronglygiven netobject; preservedrawpartial
report andrefusal, notPASS. Partialactualnetlist shows missingD0 inPTPstats
6/7/11 replacedbyLUT1 feedingD1, so constant/merge inference withheld.
V3newisolatedjob fixesnetsegmentquery viapins andrecordsLUT INIT/inputleaf
drivers/all_fanin startpoints. Nextsafe requireactualconstantfunctionproof
orrefuse firststagecoverage before routing. NoRTL/constraint/HW changes.
Maintenancehold andV7REFUSED retained.

### KD11 2026-11-07 static PTP replacement proof PASS / route V8 submitted

InventoryV3exit0/completion:stats6/7/11 missingstaticD0 replacedbyLUT1
INIT2h2(identity), I0leafdriverGND, O→D1/D; constantzero proof, no dynamic
firststage lost. Diagnostic partitiondelta previouslyproven. SYNV5 preflight
review nowPASS328dynamic/150static plus3constantLUT replacements.
Isolated kd11-implementation-20261107-v8 launchedsharedDellslot fromSYNV5,
samequalifiedGray/mailbox/controlbounds, exact328/150name manifests enforced
beforeopt. NewlocaladminresetRTLcandidate only; noexceptions/bitstream/HW.
Next collect routedsetup/hold/resetrecovery/CDC/skew/DRC/resource gates;
V7REFUSED remainslatestcompletedroute. Maintenancehold retained.

### KD11 2026-11-07 route V8 REFUSED / local release not closure

V8exit0/routed/exact328dynamic150staticinventorymarker; strictREFUSED.
WNS-.959/TNS-274.434/setup659, WHS+.079/hold0/pulse0; skew/resources/
blockingDRCclear. CDC10=33/CDC11=6(total39 vsV7=33). Localreleasecandidate
relocatesworstrecoveryto g[5].local_admin_release.rx_release stage0PRE;
nestedFIFOrecovery remains. Ordinarysetup exampleanalyzerheader→gap_i62
-.393ns; SYSselectorreset-.162; lanedecodersumreset-.043. No fullfailing
endpointcount inferencefromexamples. CandidateNOTacceptedastimingfix,
no newblindroute/waiver. Nextsafe resetentry/PLL/watchdogdomainownership
cone review andseparateanalyzergapcounteranalysis beforecandidatechange.
Allreports/comparisonretained; noHW/bitstream/maintenanceholdbypass.

### KD11 2026-11-07 isolated analyzer gap pipeline functional PASS

Source resetreview:SYSstartup OR !PLL0lock OR !PLL1lock→fabricreset; nested
FIFO port/admin/watchdog reset stillneedsownership/entryqualification.
SeparateV8ordinarysetupheader→srcmux→seqdelta→gap64counter candidateprecomputes
32bitdelta atfirstpayload rawindex38; publiccountercommit unchangedDVfall.
Isolatedcopy only, mainRTLunchanged. DellGHDL16cases85832nsPASS inclsource255,
cycleexactbaseline comparison allpublicoutputs/counters/sourcearrays each
clock. Not exhaustive/no measuredtimingbenefit. Nextsafe fullP11candidate
integration/regression thenmeasurement onlyafterproof; resetgates remain.
No newroute/HW/bitstream; V8REFUSED/maintenancehold retained.
Evidence evidence/kd11-analyzer-gap-pipeline-v1-20261107/result.json.

### KD11 2026-11-07 gap full clean simulation V1 import refusal / V2 launched

Cleanlibrary V1nativeFIFOtestPASS6912ns but fullbench elaborationREFUSED:
runner omittedexplicitkd11_diagnostic_system_tb import. Priorcopiedlibraries
contained benchentry; changedRTLpaths hadbeenverified but thosewere notclean
rebuildproof. Preserve distinction; nofunctionalPASS inferredfromV1.
V2newjobexcludesgeneratedevidence andexplicitlyimportsfullbench plusnative
resetbench; candidateanalyzer isolatedonly/mainRTLunchanged. Nextcollect
cleanfullcompletion/captures+independentbyteCRC beforemeasurement/adoption.
No newroute/HW/bitstream; V8REFUSED/maintenancehold retained.

KD11 cleanfullsimulation followup:V2explicitbench elaborated butruntime
refused missingcommands.txt incleanoutput. V3explicitlycopies frozenROOT/
commands.txt intoOUT beforebuild; newisolatedjobsubmitted, noRTLchange.
BothV1/V2 rawrefusals preserved; nextcollectV3actualcompletion/byteCRC.
NoHW/maintenanceholdbypass.

### KD11 2026-11-07 clean gap candidate P11 PASS / isolated SYNV6 submitted

V3cleanlibrary explicitbench/commandvectors exit0: nativeFIFOresetPASS6912ns
and fullP11completion202230ns. Independent9data/3reply exactbyteCRC/final
analyzerstatePASS. CandidateSHA matchesclean sim andnew frozen synthesis
source; bench/command/runner hashes andGHDL importedsource paths retained.
Isolated kd11-synth-20261107-v6 launchedsharedDellslot: SYNV5baseline minus
generatedevidence, soleanalyzerprecomputeoverride. MainRTL unchanged; no
measuredtimingbenefit claim. Nextcollectresource/retention/newnetlistaudit
thenphysicalmeasurementonlyifqualified. Reset/CDCgates/V8REFUSED retained.
NoHW/bitstream/maintenanceholdbypass.

### KD11 2026-11-07 isolated SYNV6 PASS / netlist preflight V6 pending

SYNV6exit0/completion/resourcesPASS:57536LUT/89164FF/46BRAM/64DSP/29BUFG/
8PLL/3GTP, exact8generators+8analyzers retained. DeltaSYNV5+144LUT/+256FF,
not timingbenefitproof. Candidate remainsisolated/mainanalyzerunchanged.
New kd11-control-cdc-preflight-20261107-v6 submittedsharedDellslot onSYNV6
withpreviousqualifiedbounds; nextcollectactual328/150inventorydelta+47Gray/
18mailbox andrequirement/staticproof before route. No seed/waiver/bitstream/
HW; V8REFUSED reset/CDCgates andmaintenancehold retained.
Evidence evidence/kd11-synthesis-v6-20261107/{result,comparison-v5}.json.

### KD11 2026-11-07 SYNV6 exactpreflight PASS / isolated routeV9 submitted

PreflightV6exit0/completion; exact328dynamic and150static namesmatchSYNV5,
allactual5ns/sourceperiod>5; staticGND/VCCproof,47Gray/18mailboxauditsPASS.
Isolated kd11-implementation-20261107-v9 launchedsharedDellslot fromSYNV6
withsamebounds/exactmanifests; additionally require3PTP LUT1INIT2h2/GNDinput
proof beforeopt. Soileanalyzergapcandidate remainsisolated/mainRTLunchanged,
no reset/holdexceptions/falsepaths/bitstream/HW. Next collect routecompletion
and ordinarysetupgapcounterpath plus reset/hold/CDC/skew/DRC/resource gates;
no improvement credit until measured. V8REFUSED/maintenancehold retained.

### KD11 2026-11-07 isolated route V9 REFUSED / exact gap group audit next

V9exit0/routed/exact328+150inventory/3PTPzeroguardsPASS. StrictREFUSED:
WNS-1.113/TNS-306.076/setup732,WHS+.015/hold0/pulse0; criticalCDC33+6,
skew/resource/blockingDRCclear. Worstglobalreset→g[5]portrelease stage8PRE
recovery. Ordinaryanalyzerexample nowheader→good[2][38]CE-.032, SYSselector
reset-.233, generatorreject-.022. AbsenceofgapcounterinsummaryNOTproof.
Read-only kd11-gap-route-comparison-20261107-v1 submittedsharedslot toread
V8/V9routedDCP exactgap_i/frame_gap D groups, worstslack/source/destination.
No reroute/RTLadoption/timingwaivers/HW. Candidate remainsisolated; full
designstillfails. Nextcollectexacttargetmetrics before decidingusefulness;
resetownership gates andmaintenancehold retained.

### KD11 2026-11-07 measured gap D group improvement / full endpoint audit pending

Read-onlyV8/V9routedcheckpointauditexit0:512gap_i Dpins each, worstgroup
slackV8-.393(req8ns/lane0)→V9+.418(req9ns/lane1);256newframe_gap Dpins
worst+.926(req9ns/lane1). Groupworstendpoints differ; noclaimperlaneequal
pathcomparison orfrequencychange. PositiveDgroup only, notwholeclosure.
Newread-only comparisonV2submitted onV9 addsCE/R/S/CLR/PRE endpoints,
negativepathcount andminholdquery forbothgroups. No reroute/adoption/
RTLchange/HW. Next collectcompletepin-scope metrics beforecandidateadoption
decision; V9wholeREFUSED/resetCDC andmaintenancehold retained.

### KD11 2026-11-07 target gap fullpin timing PASS / exact analyzer adopted

Read-onlyV9auditexit0:gap_i512regs/1536D-CE-resetpins,0maxviolations,
worstsetup+.234/hold+.338;frame_gap256regs/768pins,0maxviolations,
worstsetup+.518/hold+.578. Fullpin targetonly; V9whole stillREFUSED.
Mainrtl/virtual_packet_analyzer.vhd nowexactSHA of16casecycleequivalent,
cleanP11byteCRCqualified,SYNV6/V9measuredcandidate; no newcodevariant or
redundantbuild. Isolatedlocaladminreset candidate is NOT establishedtimingfix.
Remaininganalyzerheader19bit4→good[2][38]CE-.032 (1.593logic/6.104route)
source-reviewonly; nextsafe predecodeproposal mustpreservefinalCRC/drop/
source255/stalls/samecyclevisibility proof beforeRTLchange. Resetentry/
PLL/watchdog/SYSselector/CDC gates remain. NoHW/bitstream/holdwaiver;
maintenancehold retained. Evidence kd11-analyzer-gap-adoption-20261107.

### KD11 2026-11-07 isolated source predecode initialPASS / allsource matrix

Sourcebit→per-sourcecounterCE candidate isolatedonly:11bitonehot captured
atfirstpayloadindex38, good/last update selectedlocally but finalCRC/header/
length/duplicate/reorder gating andsamecyclevisibility unchanged. Initial
16source4cases cycleexactallpublicoutputsPASS85832ns; no mainRTLchange or
timingprediction. V2matrixparameterizesmask+source andgenerates16cases each
forall11sources(176total), includingwrongsource/source255/stalls/short/CRC.
Dellsharedslotruninprogress. Nextcollectall11markers beforecleanP11proof
andmeasurement. Reset/CDC/V9wholeREFUSED remain; noHW/maintenanceholdbypass.

### KD11 2026-11-07 sourcepredecode176case PASS / cleanP11 submitted

All11SOURCE_MATRIX_PASS markers0..10 exactlyonce/exit0:16cases each,
176cycleexactcases total. Singlearmedsource percase withwrongsource/source255,
CRC/header/payload/sequence/length/ready stalls andnoearlycommit; notexhaustive
orconcurrentmultisourceproof. Reproduciblematrixvectors script retained.
Cleanisolated kd11-source-full-system-20261107-v1 launchedsharedDellslot,
explicitbench/commandvectors, no generatedlibrarycopied. Soileanalyzeroverride,
mainRTLunchanged. Nextcollectcompletion/nativeFIFO+9data3reply independent
byteCRC beforetimingmeasurement. V9wholeREFUSED/resetCDC/maintenancehold
remain; noHW/bitstream/reroute.

### KD11 2026-11-07 clean sourcepredecodeP11 PASS / isolated SYNV7 submitted

CleanfullP11actualUNISIM/nativeFIFO tests exit0/completion202230ns; independent
9data/3reply exactbytesCRC/finalstatePASS. Source/commands/bench/runnerhashes
andGHDL importedpaths retained; analyzercandidateSHA matchesnew synthfreeze.
Isolated kd11-synth-20261107-v7 launchedsharedDellslot fromSYNV6baseline
minusgeneratedevidence withsoleanalyzeroverride. Prior176cycleexactcases
retained; mainRTLunchanged. No measuredbenefitprediction. Nextcollectresources
retentionandnewnetlistconstraints beforephysicalroute measurement.
V9wholeREFUSED/resetCDC andmaintenancehold retained; noHW/bitstream.

### KD11 2026-11-07 isolated sourcepredecode SYNV7 PASS / preflightpending

SYNV7exit0/completion/resourcecapsPASS:53893LUT/89251FF/46BRAM/64DSP/
29BUFG/8PLL/3GTP, exact8generator+8analyzerinstances retained. Measured
SYNV6delta-3643LUT/+87FF, nottimingbenefitproof. Isolatedcandidate remains
mainRTLunchanged. New controlCDCpreflightV7submittedsharedDellslotusing
SYNV7checkpoint; nextrequireexact328/150namecoverageorreviewdelta, source
period/5ns/staticproof+47Gray/18mailbox beforephysicalroutingmeasurement.
No waiver/route/HW/bitstream; V9wholeREFUSED/resetCDC/maintenanceholdretain.
Evidence evidence/kd11-synthesis-v7-20261107/{result,comparison-v6}.json.

### KD11 2026-11-07 SYNV7 exactpreflight PASS / sourcepredecode routeV10

PreflightV7exit0/completion:exact328dynamic150staticnames unchanged; all
actual5ns/sourceperiod>5/staticGND-VCC,47Gray/18mailboxauditsPASS.
Isolated kd11-implementation-20261107-v10 launchedsharedDellslot onSYNV7;
samebounds/exactmanifests/3PTPconstantguards, no seed orwaiverchanges.
Aftersole route read-onlytargetgroups good/last/frame_source D-CE-reset
setup/hold/slack/negativepathcounts+3worstpaths recorded; nonemptyrequired.
No mainRTLadoption/bitstream/HW. Nextcollectwholegates andspecificgoodCE
benefit withoutinferringclosurefromarea. V9REFUSED/resetCDC/maintenancehold
retained. Evidence evidence/kd11-implementation-v10-20261107/result.json.

### KD11 2026-11-07 V10 targetgood stillFAIL / finalreporting active

V10sole routefinished; jobstillinreport_methodology, no exit/completion
credit yet. Read-onlygroups:good5632regs/16896pins6maxfail/worst-.037/
hold+.183; last2816/8448pins0fail/setup+.138/hold+.121;source88/264pins
0fail/setup+2.118/hold+.263. Criticalgood nowrun7→good[0][52]CE, notsource
select alone. CandidateNOTadopted; no newroute. Analysis-onlynextproposal
precheckstableheader/runatpayloadentry withshortframefallback andfinalCRC
commit preserved; requiresboundary/cycleproof beforeimplementation.
Nextcollect terminalwholegates/rawcheckpoint first. MainRTLunchanged,
noHW/bitstream; maintenancehold retained.

### KD11 2026-11-07 V10 terminalREFUSED / headerprecheck isolatedmatrix

V10terminalexit0/fullroutecheckpoint; WNS-1.060/TNS-280.404/setup612,
WHS+.038/hold0/pulse0, criticalCDC33+6. WholeREFUSED andtargetgood6fail
retained; sourcepredecodeNOTadopted. Newisolatedheaderprecheckcandidate
cachesstableheader/run/mask/sequencebounds atfirstpayloadindex38; index<39
usesoriginalevaluation, finalCRC/length/protocol/duplicate/reordercommit
unchanged. MainRTLunchanged. MatrixsubmittedDellslot:11sources×20cases
(16existing+rawtruncation37/38/39/40)=220; alloutputs cyclecomparedagainst
previousisolatedsourcecandidate. Legacybenchcompletionlabel says16cases;
actualcasecount derivesfromvectorinput loop, notlabel. NoPASS/timingcredityet.
Nextcollectall11markers andboundarycounterproof beforecleanP11measurement.
NoHW/bitstream/maintenanceholdbypass; resetCDCgatesretain.

### KD11 2026-11-07 header boundary fixture refusal retained / correctedV2

HeaderprecheckV1exit1 source0case16 expectedcounter6(content) mismatch.
Raw37bytes omitspayloadheaderbyte29(size-low=60); initializedmissingbyte0
correctlycausescontenterror inreferenceandcandidate (no cyclemismatch before
expectedassertion). NotfunctionalPASS/RTLfailurecredit. V2changesONLYexpected
contentcounter0→1 forraw37caseforeach11sources; candidate/reference/bench/
runner hashes unchanged, exactlyonevectorheaderlinechange/source verified.
Newisolated220case matrixsubmittedDellslot; nextrequireall11markers and
boundarycounter/cycleproof beforecleanP11. No mainRTL/newmeasurement/HW,
V10REFUSED/resetCDC/maintenancehold retained.

### KD11 2026-11-07 headerprecheck220cases PASS / cleanP11 submitted

CorrectedV2exit0/all11source markers exactlyonce; vectorparsing verifies20
cases/source=220, outputs cycleexactagainstprevioussourcecandidate. Includes
raw37/38/39/40boundaryfallback/cachecases, priorCRC/payload/run/source255/
sequence/stallcases. Legacy16casemarkerlabel notusedforcount; reproducible
correctedvectorsscriptretained. Notexhaustive/resetinframeproof.
Cleanisolated kd11-header-full-system-20261107-v1 launchedsharedDellslot,
explicitbench/commandvectors andsoleanalyzeroverride; no mainRTLchange.
NextcollectnativeFIFO/fullcompletion9data3reply byteCRC beforemeasurement.
NoHW/bitstream; V10wholeREFUSED/resetCDC/maintenancehold retained.

### KD11 2026-11-07 clean headerprecheckP11 PASS / isolated SYNV8 submitted

CleanfullP11actualUNISIM/nativeFIFO tests exit0/completion202230ns; independent
9data/3reply exactbytesCRC/finalstatePASS. Prior220cycleexactcases retained;
sourceSHA matchesclean sim andnew frozen synthesis, bench/commands/runner
hashes+GHDL importedpaths retained. Isolated kd11-synth-20261107-v8 launched
sharedDellslot fromSYNV7baseline minusgeneratedevidence, soleanalyzeroverride.
MainRTLunchanged/no predictedtimingbenefit. Nextcollectresource/retention
andnewnetlistconstraints beforephysicalroutingmeasurement. V10wholeREFUSED/
resetCDC/maintenancehold retained; noHW/bitstream.

### KD11 2026-11-07 isolated headerprecheck SYNV8 PASS / preflightpending

SYNV8exit0/completion/resourcecapsPASS:52702LUT/89240FF/46BRAM/64DSP/
29BUFG/8PLL/3GTP, exact8generator+8analyzerinstances retained. Measured
SYNV7delta-1191LUT/-11FF; no timingbenefitproof. Isolatedcandidate remains
mainRTLunchanged. New controlCDCpreflightV8submittedsharedDellslotusing
SYNV8checkpoint; nextrequireexact328/150inventoryorreviewdelta, source
period/5ns/staticproof+47Gray/18mailbox beforephysicalroutingmeasurement.
No waiver/route/HW/bitstream; V10wholeREFUSED/resetCDC/maintenanceholdretain.
Evidence evidence/kd11-synthesis-v8-20261107/{result,comparison-v7}.json.

### KD11 2026-11-07 SYNV8 exactpreflight PASS / headerprecheck routeV11

PreflightV8exit0/completion:exact328dynamic150staticnames unchanged; all
actual5ns/sourceperiod>5/staticGND-VCC,47Gray/18mailboxauditsPASS.
Isolated kd11-implementation-20261107-v11 launchedsharedDellslot onSYNV8;
samebounds/exactmanifests/3PTPconstantguards,no seed/waiverchanges.
Aftersole route read-onlytargetgroups good/last/frame_source/frame_header_bad/
gap_i/frame_gap D-CE-reset setup/hold/negativepathcounts recorded;nonempty
required. Candidateoutside mainRTL; no adoption/bitstream/HW. Nextcollect
wholegates andgoodCE/newheaderregistermetrics withoutinferringclosurefrom
area. V10REFUSED/resetCDC/maintenancehold retained.

### KD11 2026-11-12 storage update / V11 terminal / sequenceprecheck

Owner updatedAGENTS confirms1TBnowinternalNVMe, USBalias samefilesystem;
old256GBUSBreadonly preserved. Historicalphysicalswapwindow is no longer
KD11 blocker; noHW performed because candidate timing/CDC inadmissible.
V11terminalexit0/routecheckpoint:WNS-.994/TNS-288.381/setup684,WHS+.039/
hold0/pulse0,criticalCDC33+6; wholeREFUSED. Targetgood2fail/worst-.006,
last+.151/source+1.709/headerbad+2.169/gap+.420/framegap+1.150 setupclear,
alltargetholdpositive. CandidateNOTadopted. Residualheader19bit6→goodCE
throughseq/lastselection reviewed; newisolatedsequenceprecheck computes
duplicate/reorderflagsatpayload38, consumesonlyafterfinalvalidframegate.
220casecyclematrixsubmittedDellslot kd11-analyzer-sequence-precheck-20261112-v1.
Nextrequireall11markers/boundaryproof beforecleanP11; no measuredbenefit
claim/mainRTLchange/newroute/bitstream/HW. ResetCDCgates remain.

### KD11 2026-11-14 sequenceprecheck220cases PASS / cleanP11 submitted

SequenceprecheckV1exit0/all11source markers exactlyonce; actualvectorparsing
confirms20cases/source=220, completion87992ns. Allpublicoutputs cycleexact
againstpreviousheadercandidate includingduplicate/reorder/CRC/source255/
stalls/raw37-40boundarycases. Notexhaustive/concurrentmultisource/resetinframe
proof. Cleanisolated kd11-sequence-full-system-20261114-v1 launchedshared
Dellslot, explicitbench/commandvectors, no generatedlibrarycopied; sole
analyzeroverride, mainRTLunchanged. NextcollectnativeFIFO/fullcompletion/
9data3reply independentbyteCRC beforemeasurement. V11wholeREFUSED/resetCDC
retained; noHW/bitstream. HistoricalSSDswapwindow endedperowner20261112
instructions; no hardwareadmission inferredfromstoragecompletion.

### KD11 2026-11-14 clean sequenceprecheckP11 PASS / isolated SYNV9

CleanfullP11actualUNISIM/nativeFIFO tests exit0/completion202230ns; independent
9data/3reply exactbytesCRC/finalstatePASS. Prior220cycleexactcases retained;
sourceSHA matchesclean sim andnew frozen synthesis, bench/commands/runner
hashes+GHDL importedpaths retained. Isolated kd11-synth-20261114-v9 launched
sharedDellslot fromSYNV8baseline minusgeneratedevidence, soleanalyzeroverride.
MainRTLunchanged/no predictedtimingbenefit. Nextcollectresource/retention
andnewnetlistconstraints beforephysicalroutingmeasurement. V11wholeREFUSED/
resetCDC retained; noHW/bitstream. SSDswap historicalhold no longerblocker.

### KD11 2026-11-14 isolated sequenceprecheck SYNV9 PASS / preflightpending

SYNV9exit0/completion/resourcecapsPASS:52936LUT/89258FF/46BRAM/64DSP/
29BUFG/8PLL/3GTP, exact8generator+8analyzerinstances retained. Measured
SYNV8delta+234LUT/+18FF; no timingbenefitproof. Isolatedcandidate remains
mainRTLunchanged. New controlCDCpreflightV9submittedsharedDellslotusing
SYNV9checkpoint; nextrequireexact328/150inventoryorreviewdelta, source
period/5ns/staticproof+47Gray/18mailbox beforephysicalroutingmeasurement.
No waiver/route/HW/bitstream; V11wholeREFUSED/resetCDCretain.
Evidence evidence/kd11-synthesis-v9-20261114/{result,comparison-v8}.json.

### KD11 2026-11-14 SYNV9 exactpreflight PASS / sequenceprecheck routeV12

PreflightV9exit0/completion:exact328dynamic150staticnames unchanged; all
actual5ns/sourceperiod>5/staticGND-VCC,47Gray/18mailboxauditsPASS.
Isolated kd11-implementation-20261114-v12 launchedsharedDellslot onSYNV9;
samebounds/exactmanifests/3PTPconstantguards,no seed/waiverchanges.
Aftersole route read-onlytargetgroups good/last/frame_source/frame_header_bad/
gap_i/frame_gap/frame_duplicate/frame_reordered D-CE-reset setup/hold/
negativepathcounts recorded;nonemptyrequired. Candidateoutside mainRTL;
no adoption/bitstream/HW. Nextcollectwholegates/goodCE/newflagmetrics.
V11REFUSED/resetCDCretain. SSDswap no longerblocker.

### KD11 2026-11-14 V12 terminalREFUSED / good reset-vs-data audit

V12exit0/checkpointgenerated; fullstrictreviewREFUSED, rawmetrics retained.
Alltargetgroups exceptgood have0maxfails/positivehold; good16fail/worst-.083
fromlane5release_pipe[1] togood[6][46]/R, notCE. No inferenceall16arereset.
No newRTL/route/adoption. Read-only kd11-good-pin-scope-20261114-v1 submitted
afterparentterminal0 guard:5632goodregs splitD/CE vsR/S/CLR/PRE, max/min/
negativepathcounts+5worstpaths. Nextcollectscopeproof before deciding
sequencecandidateusefulness orresetfanoutnextstep. MainRTLunchanged; noHW/
bitstream/waivers. SSDswap no longerblocker; resetCDC gatesremain.

### KD11 2026-11-14 goodD/CE allPASS / resetlocality read-only next

Pinscopeauditexit0/completion:goodD/CE11264pins0setupfail/worst+.320/
hold+.235;reset5632pins16setupfail/worst-.083/hold+1.057. Thusall16
reportedgoodgroupfailures are reset, notdataCE. V12wholeREFUSED remains;
sequence/header/sourcecandidate notadopted. No furtheranalyzerlogicchange
justifiedbythismeasurement. Read-only kd11-reset-locality-20261114-v1
submittedDellslot fromsameV12routedDCP:exact8lane release_pipe[1]sources,
leafloadcounts/pintypes/analyzer-generator-decoder consumers andplaced
SLICEboundingboxes. Nextcollectactualfanout/locality beforephysicalreset
replicationproposal; no newroute/RTL/resetlatencychange/waiver/HW/bitstream.
Evidence evidence/kd11-good-pin-scope-v1-20261114/result.json.

### KD11 2026-11-14 resetlocality measured / installedphysopt help

Read-onlyV12resetlocalityauditexit0/completion/all8sourcesunique. Perlane
2897..2903directleafloads incl1988analyzer/2815syncR; wideSLICEboundingboxes
(roughlyX0..163,Y5..249 acrosslanes) retainedwithsourceLOC. Counts alone
notproofphysicalreplication willhelp; no resetstage/latencychange proposed.
InstalledVivado2025.2 help-onlyjob kd11-physopt-help-20261114-v1 submitted
sharedDellslot(no designloaded) toverify exact supportedfanoutreplication
options/restrictions beforeconcretescopedexperiment. Nextcollectofficial
localtoolhelp thenreviewoneboundedsame-DCP physicalreplication scope; no
blindreroute/RTLadoption/waiver/HW/bitstream. V12wholeREFUSED/resetCDCremain.

### KD11 2026-11-14 installedreplicationhelp PASS / scopedexperiment

HelpV1exit0but bareTclhelpreturnedtextnotprinted; V2explicitputs captures
installed2025.2 support:phys_opt_design -force_replication_on_nets forces
selecteddriverreplicationbasedonplacedloads, manualreviewrequired.
Oneisolated kd11-reset-replication-20261114-v1 launchedDellslot fromexact
V12routedDCP:8measuredlane release_pipe[1]Qnets only; no RTL/attributes/
retime/constraints/route_design changes. Before/afterFDcellREF/ASYNC_REG/
DONT_TOUCH/LOC/inputnetreceipts+experimentalcheckpoint/route_status retained.
No improvement/adoption/functionalequivalencecredityet. Nextverifyactual
replicas/controlD-clock-reset/attributes androute status before considering
oneincrementalroute. No ASYNC_REG/DONT_TOUCH bypass on refusal; noHW/bitstream.
WholeV12timing/CDC remainsREFUSED.

### KD11 2026-11-14 postroute replication API refusal / placedV2

ReplicationV1exit1:installedVivado explicitlyrefuses force_replication_on_nets
inpostroutephysical synthesis. Barehelp generalpostroute note notoption
supportproof; rawerror/before receipt retained, no aftercheckpoint. No
attributeoverride/bypass. NewisolatedV2 usesSYNV9+exactV12constraints,
opt/place/defaultphysopt prefix thenONE8netforce_replication atpostplace.
Stopsafterbefore/afterpropertyreceipts+placedcheckpoint; no route_design,
retime, seed/constraint/RTLchange. SharedDellslot/1800timeout. Nextcollect
actualreplicas/control/ASYNC_REG/DONT_TOUCH properties before deciding
anyroutingmeasurement. No predictedbenefit/adoption/HW/bitstream; whole
V12timing/CDC stillREFUSED. Evidence kd11-reset-replication-v2-20261114.

### KD11 2026-11-14 placedreplication stillrunning / receipt audit prepared

V2currentlyplacephase3.7, noafterreceipt/completionyet; noPASScredit.
Preparedstrictscopedreceipt auditor:exact8baselineFDPE/FDCE drivers with
completeD/C/CE/PRE-orCLR, candidateownerprefixes, identicalprimitive/input
nets/ASYNC_REG/DONT_TOUCH. No-op reportsNO_REPLICATION_NOT_A_TIMING_FIX;
scopedmatchnotwholeLEC/CDC/placement/timingproof. SixsyntheticcontrolsPASS
matchingclone/noop/Dmutation/resetmutation/ASYNCremoved/missinglane.
Nextcollectactualbefore-after andapplyauditor beforeanyroute decision.
No newjob/RTL/attributes/waiver/HW/bitstream. WholeV12REFUSED remains.

### KD11 2026-11-14 replicationV2 NOOP / explicitdistributioncontract

V2exit0/completionbut8before8after/0newcells; strictreceiptNO_REPLICATION.
VivadoPhysopt32-723skipsall8ASYNC_REG drivers, cannotcopyconstraints.
Protectionretained; no routingunchangednetlist/no timingfixcredit.
Alternativecontractonly:protected2flopreset pluslocalregisteredhold and
ORprotectedreset; release3edges vsprior2, asyncassert/stoppedclockretention
andcommandadmissioncloseduntilallgroupsreleased. SixPythonbehavioral
contractcasesPASS, notRTL/metastability/timingproof. No implementation/main
change. Nextsafe actualVHDL/UNISIM pulse/stoppedclock/reasserttests then
mailbox/decoder/snapshotresetadmissionproof beforeintegration. NoHW/bitstream/
ASYNC_REGremoval/waiver; wholeV12REFUSED remains. Evidence
kd11-reset-distribution-contract-v1-20261114/{proposal,model-report}.json.

### KD11 2026-11-14 isolated resetdistribution actualUNISIM PASS

Dellslot/nativeactualUNISIM exit0/completion769ns:twoFDPEsyncstagesretain
ASYNC_REG,16FDRElocalhold+LUT2OR explicitretention. Startup3edgerelease,20
subcycleassertions,stoppedclockpulse/100nshold,reassertduringrelease,10cycle
sustainedreset,16groups/admitlockstepPASS. Releaseaddsdeclared1edge; assertion
via protectedbase reset includingstoppedclock. Notmetastability/physicalCDC/
timing/synthesisretentionproof. Isolatedonly/no mainRTLunchange. Nextsafe
mailbox/decoder/snapshot commandadmission/resetabort tests beforeintegration
andphysicaldistribution/retentionmeasurement. NoHW/waiver/bitstream;V12whole
REFUSED remains. Evidence kd11-reset-distribution-unisim-v1-20261114/result.json.

### KD11 2026-11-15 managedreset admission/abort UNISIM PASS / fullP11

Isolatedmanagedwrapper usesdistributionGROUPS1perlane andadmit gates on
decodervalid/mailboxACK; SYSsidequeueacceptancewhiletargetstopped remains
allowed, notcommandapplication. ActualUNISIM managedtestexit0/completion
35717ns plusisolateddistributionPASS:8unequalclocks exacttraffic/snapshots;
pendingARM+snapshot onstoppedlane0 abortedbyglobalreset, including SYSclock
stopped; freshcommands acceptedexactlytwice(ARM/DISARM),noreplays/countercarry.
Extra1releaseedge explicit. Notfinalfanoutpartition/physicalCDC/timingproof.
CleanP11 kd11-reset-full-system-20261115-v1 submittedsharedDellslot fromsame
source minusgeneratedevidence. Nextcollectfullcompletion/independent9data
3replyCRC thenconcreteper-consumerpartition/retentionproof. MainRTLunchanged,
noHW/bitstream/waiver; V12wholeREFUSED remains.

### KD11 2026-11-15 resetGROUP1 fullP11 PASS / source resetpartition prep

CleanfullP11GROUP1resetintegrationexit0/completion202230ns; independent9data/
3reply exactbytesCRC/finalstatePASS. Notfanoutsolution/physicalqualification.
Concretepartitionproposal:controlanalyzer+11sourcegood/lastpairs+generator+
decoder=14groups/lane. Firstisolatedstep factors11source storageprocesses
withsame-edge clear/advance events andoptionaldistributedresetinputs(default
commonreset). V1compileREFUSED ambiguousheaderconcat before simulation;
V2explicitstd_logic_vector qualification fix, new220casecyclematrixsubmitted
Dellslot. No functionalPASScreditoroptionintegrationyet; mainRTLunchanged.
Nextcollectall11markers thenexplicitdistributedresetmapping/admissionproof
beforeintegration/synthesis. NoHW/bitstream/waiver; V12wholeREFUSED remains.

### KD11 2026-11-15 sourcefactor220PASS / explicit14groupintegrationPASS

SourcefactorV2exit0/all11markers220cases commonreset allpublicoutputs
cycleexact. Isolated14groupmapping nowimplemented:0analyzercontrol,1..11
source0..10good-last,12generator,13decoder/inflight. Bankgenericdefaultfalse
retainscommonresetinterface; candidatewrappertrue/routesexplicitvectors.
Allgroupadmit gatesdecoder/ACK. ActualUNISIM partitiontestexit0/completion
35717ns plusdistributiontestPASS:8clockstraffic/counters/snapshots,stopped
lane/SYS resetabort/freshcommandsexact. Notdistributedallsourceexhaustive/
synthesisretention/locality/timingproof. CleanP11partitionfullsystemV1
submittedDellslot fromsamefrozen sources, no generatedlibrary. Nextcollect
9data3reply independentbyteCRC andverifyphysical112localdriverretention/
loads beforetimingclaim. MainRTLunchanged; noHW/bitstream/waiver;V12REFUSED.

### KD11 2026-11-15 clean14groupP11 PASS / SYNV10 retentionmeasurement

CleanP11partitiontestexit0/completion202230ns; independent9data/3reply exact
bytesCRC/finalstatePASS. FourcandidateRTL SHA matchsim/new synthsource.
Isolated kd11-synth-20261115-v10 launchedsharedDellslot fromSYNV9baseline
minusgeneratedevidence withsourcefactor/bankmapping/managed14group/newreset
primitives andauditedsynthscript. Required112FDRElocalhold+112LUT2OR+16
ASYNC_REG FDPEsyncbits, retainedDONT_TOUCH, inputdriver andleafloadreceipts
beforecheckpoint/completion. No retention/fanout/timingcredityet. Nextcollect
exactnetlistcounts/INIT/controls/groupconsumerbindings/resources, then
newconstraints/preflight onlyifcomplete. MainRTLunchanged/noHW/bitstream/
waiver;V12wholeREFUSED/resetCDCremain.

### KD11 2026-11-15 SYNV10 retentionPASS / consumerbinding query

SYNV10exit0/checkpoint/markers/resourcesPASS:48504LUT/89375FF/46BRAM/
64DSP/29BUFG/8PLL/3GTP,8generators/analyzersretained. Exact112FDREholds
INIT1/DONT_TOUCH1 drivenownlaneprotectedstage1;112LUT2OR INIT4hE/retained
I0ownstage1,I1ownholdQ;16FDPEsyncASYNC_REG1. Notphysicaltiming/CDCproof.
Sourcegroups have2directloadsincludingreset-clearcombination; directcount
isnot96counterbindingproof. ConsumerqueryV1NOT_LAUNCHED localnameassertion
(/local_hold vs .local_hold generatequalifier), preservedandcorrected.
Read-onlyV2submittedDellslot totrace88sourceOR→analyzerlogic→resetpins with
perpinrows(no truncation). Nextrequirecorrectsourcegood/last mapping before
newconstraintpreflight/route. MainRTLunchanged/noHW/bitstream/waiver;V12FAIL.

### KD11 2026-11-15 exactsource resetconsumerbindings PASS / preflightV10

Read-onlyconsumerV2exit0/completion. Exact8lanes×11sourcegroups:eachlocalOR
feedsoneanalyzerreset-clearLUTwhoseoutput drivesexact96R pins:64good+32last
ofsame lane/source_storage/sourceindex. All8448pins unique/complete, no
wrongsource/crosslane/missingextra pins. StructuralnotBooleanLEC/physicalCDC/
timingproof. SYNV10retention/resources/functionalproof retained. Newisolated
controlCDCpreflightV10 submittedsharedDellslot usingSYNV10 andpriorconstraints;
nextrequireactualcoverage/staticdriver/sourceperiod audits andexplaineach
inventorydelta before routing. No mainRTLadoption/HW/bitstream/waiver.
V12wholetiming/CDCREFUSED remains; historicalSSDswapnotblocker.
Evidence evidence/kd11-reset-consumers-v2-20261115/result.json.

### KD11 2026-11-15 SYNV10 exactpreflight PASS / 14group routeV13

PreflightV10exit0/completion:exact328dynamic150staticnames unchanged; all
actual5ns/sourceperiod>5/staticGND-VCC,47Gray/18mailboxauditsPASS.
Isolated kd11-implementation-20261115-v13 launchedsharedDellslot onSYNV10;
samebounds/exactmanifests/3PTPconstantguards and112hold/112OR/16sync audit
rerunoninputcheckpoint. No seed/waiverchanges. Targetqueriesadaptnew
source_storage hierarchy; exact5632good/2816last bitsrequired,plus112local
hold bits, otheranalyzerflags/gap metrics D-CE-reset setup/hold afterroute.
Candidateoutside mainRTL; no adoption/bitstream/HW. Nextcollectwholegates
andresetpinsetup/fanout/locality metrics withoutclaimingclosurefromretention.
V12wholeREFUSED/resetCDCretain.

### KD11 2026-11-21 native full-system XPM comparison PASS

Frozen baseline and sync_reset-only XPM candidate both passed actual native
XSim P11 simulation and independent validation of 9 data frames and 3 replies.
All three SFP simulation output streams are byte-identical between variants.
Evidence: `evidence/kd11-xpm-system-v2-20261121/pipeline-result.json`.
The gated full synthesis measurement is running on Dell with matching source
hashes; actual reset topology and native constraints require review before route.
No main RTL adoption or hardware access. V24 timing/CDC refusal remains until
a new routed candidate passes; simulation gives no cold-boot or MTBF credit.

### KD11 2026-11-24 continuation after power failure

Native baseline/candidate XSim passed exact packet bytes and CRC on all three
SFP streams. Full XPM synthesis passed at 53571 LUT / 89963 FF / 46 BRAM / 64 DSP.
Actual reset structure, all 830 hold equations, and 388 native reset exception
endpoints plus 194 finitely timed intra-macro paths passed their scoped audits.

The historical mailbox bounds segmented Q-pin timing paths; 18 old skew
constraints had zero endpoints. Those old reports cannot establish closure.
New bounds use source register cells with the same 5 ns / 4 ns budgets. Two
PLL-fed telemetry chains are separately proven unused and freshly guarded:
four FDCE INIT0, CE1, CLR0, first-stage Q feeds only second-stage D, final Q
has no loads. Current inventory is 326 used dynamic / 153 static controls.

Corrected preflight V4 is computing the full skew report on verified Dell
192.168.2.20 (original pinned SSH key alias 192.168.2.7). Route V2 is prepared
and automatically gated on successful preflight, zero segmentation, 62
nonempty skew constraints and 18 actual 5 ns mailbox requirements. No new
routed timing result, bitstream or hardware admission exists yet. FPGA SRAM
state is unknown after the outage. Current machine-readable checkpoint:
`evidence/kd11-current-qualification-20261120.json`.

### 2026-11-25 measured continuation

The bridge-retention reference now has routed setup +0.051 ns, hold +0.061 ns
and pulse +2 ns, zero failing timing endpoints, all 62 skew constraints nonempty
and passing, no segmentation or router missing-path warning, and no blocking DRC.
Hardware admission still fails CDC review (129 CDC-10 and 22 CDC-11).
The exact sequential telemetry cone from the three captured link bits contains
seven FDREs and only uart_tx as output; this is isolation evidence for that
routed reference, not a blanket CDC waiver.

The isolated shared-virtual-admin candidate passed full native simulation
(9 data + 3 replies, bytes/CRC and all three baseline SFP streams equal) and
synthesis (53,989 LUTs, 90,076 registers, 46 BRAM tiles, 64 DSP). All 339 bridge
storage equations pass 128 Boolean cases per bit and four unsafe mutants fail.
The native reset inventory remains 572 FFs: no removal is assumed from RTL.
Fresh CDC/topology measurement is running on the frozen new synthesis DCP.
Previous routed margins do not qualify the new candidate. Main RTL is not
adopted, no board access occurred, and SRAM state remains unknown after outage.

Shared-admin continuation: clocked synthesis CDC reports 45 CDC-10 and six
CDC-11; the six are the physical link status dual consumers. The earlier
unclocked zero-finding CDC report is explicitly refused. Fresh preflight
passed exact 326 used controls, 150 static sources, 47 Gray groups and
18 bounded mailboxes. Actual fanout proves all eight virtual ATX final
stages unused, all eight shared AR stages used, and all three physical
AR/ATX pairs independently used. Gated offline routing has started; no
bitstream or hardware admission is implied.

Shared-admin routing completed: setup +0.044 ns, hold +0.050 ns, pulse +2 ns,
zero failing endpoints. All62 skew constraints are nonempty and passing; no
segmentation or missing-path warning, no blocking DRC, resources pass.
Routed CDC has121 CDC-10 and6 CDC-11. Compared by rule/destination,24 former
critical endpoints disappeared and none appeared; optimizer source names
differ, so this comparison does not establish source-cone equivalence.
Fresh exact127 two-stage structure query is running on this route DCP.
CDC/reset/startup/physical status isolation review remains pending; no hardware
admission, bitstream generation or board access occurred.

2026-12-04: isolated 16 KiB egress candidate synthesis completed. Measured 54158 LUT, 90220 FF, 68 BRAM, 64 DSP. Exact 339-bit storage next-state/enable/reset equation proof passed, including four refused mutants. Fresh unchanged-constraint preflight runs on Dell in kd11-buffer16-preflight-20261204-v1; bounded collector preserves strict membership checks. Raw CDC classification, fresh native protocol regression and routed timing/skew/integrity remain pending. No new hardware image admitted; last measured hardware remains restored KD09.

2026-12-04 correction: the earlier 13-file binding omitted two compiled files. Buffer16 v1 also used a non-split reject counter and omitted RESET_HELD=>false in the control-plane reply mailbox. Its synthesis/resource/native P11 results are preserved but do not qualify a one-parameter capacity change; admission explicitly refused. The raw CDC delta exposed this mismatch. Buffer16 v2 restores both qualified files. All 241 baseline compilation inputs (common, Xilinx, adapters, RTL, generated top and init files) now differ only in switch_system.vhd OBUF_KBYTES4->16, with exact textual patch verification. Fresh corrected native P11 runs in one unique Dell job; synthesis is gated on its exact byte/FCS baseline equality and rechecks S10 tool readiness before any fallback. Main RTL and physical KD09 remain untouched.

2026-12-04 corrected buffer16 continuation: native P11 v2 PASS (three replies, nine data frames, exact baseline bytes/FCS). Corrected synthesis remains running; no routed timing claim. Bounded route controller waits for complete corrected synthesis, 339-bit equation proof, exact 19345-row CDC multiset and original physical bounds. Rechecks S10 tool validation before any Dell fallback. Uses unchanged qualified route constraints with all recursive script dependencies and expected control/static/Gray inventories. No timing waiver, bitgen or hardware action; any gate failure stops the chain for offline review.

2026-12-04 corrected buffer16 v2 synthesis PASS: 54195 LUT, 90220 FF, 68 BRAM, 64 DSP; DCP e56fa27992b9ebd2cf86c707a5b28b248311a2571ff9c0f8c8a7e812448cbf3c. Actual 339-bit next-state/enable/reset equation proof and four mutant refusals PASS. These measured resources supersede the refused v1 variant values. Fresh CDC preflight running on this exact DCP (PID292134), with route controller waiting for exact baseline equivalence and bounds PASS. No new hardware image admitted.

2026-12-04 corrected buffer16 v2 preflight PASS: all 19345 CDC detail tuples match the qualified 4 KiB baseline exactly, including clock pair, rule, severity, description, depth, timing exception and source/destination; no aliases or waived deltas. Existing 326 dynamic/150 static controls, 47 Gray and 18 mailbox bounds checks passed. Implementation actually running (Dell PID292879, kd11-buffer16-route-20261204-v2). Fresh postroute raw export/query prepared separately; old topology/integrity results do not qualify the new route. No bitstream/hardware admission yet.

2026-12-04 corrected buffer16 route completed: DCP 8c7c0c99c53ac871aabf4eb8172281e30594ff7d86d8e7f366bfbe8e02030683, setup +0.026 ns, hold +0.056 ns, pulse +2.000 ns, zero failing endpoints. Resource/DRC/skew checks passed; 62 nonempty skew groups. Raw CDC findings retained pending fresh structural/reset/consumer/census qualification. S10 Vivado became validated at 14:59 UTC; Dell query gate stopped before launch, then actual postroute query submitted via HP worker as GRAVIQ-KD11-BUFFER16-POSTROUTE-001, job 20261204T150918Z-9477c3c3. Explicit ten-file/DCP allowlist only; isolated S10-to-PW VPN active. HP automatic result/accounting fetch and local bounded collector active. No hardware image admission or programming.

2026-12-04 corrected buffer16 v2 full digital qualification PASS. Explicitly proved 516 RAM64X1D macros map to 1032 RAMD64E halves; the parser now models these physical children and asynchronous reads. Every physical cell/ref on all 29 clock buffers matches, including two empty buffers; all 329 reset outputs and 143627 native endpoints match the expanded EDIF exactly. 264 async preset crossings are covered by fresh native reset structures; no unknown sources/boundaries/crossings. Final same-DCP/source/native/timing/skew/reset/consumer/memory proof bindings saved in kd11-buffer16-qualification-v2-20261204/review.json. Bitgen submitted on S10 as 20261204T160508Z-be834ce0, no hardware action. Physical higher-load loss-free qualification remains pending.

2026-12-04 BUFFER16 PHYSICAL PASS: one bounded SRAM trial under six canonical Optiplex locks and the canonical EKF FD0 lease. Golden KD09 freshly ready before candidate. Native known-rate stage 5376/5376 NIC data frames; higher-frequency stage 86016/86016, seven simultaneous sources x4096/source x3 physical NICs. Independent replay reconstructed every payload/header/sequence and all 46 control replies; generator/analyzer/NIC/kernel counters conserve exactly, zero missing/invalid/duplicates/reordering/kernel drops. This is finite 10x configured offered-frequency qualification, not line-rate/soak or independent wire-FCS capture. KD09 restored and freshly ready on all three links. All 12 temporary host actions reversed and two fresh profile/management checks passed; exact transient runtime recreation is not claimed. All leases released. New bit SHA c2c17f8f1c985d1f4bb54b1fdc13d40f76995eb4d8af4b27c77474f89e9b21f8. Report: evidence/kd11-buffer16-native-load-v1-20261204/physical-review.json.

Canonical main sources now match all 241 compilation inputs of the tested image. Adopted only switch_system.vhd (16 KiB output queues), kd11_control_plane.vhd (qualified retained reply storage), virtual_packet_generator.vhd (qualified split rejection counter). Pre-adoption versions and exact patch preserved in evidence/kd11-buffer16-main-adoption-v1-20261204/. No new compilation needed for byte-identical tested inputs. Current physical retained image remains KD09 after the required restoration; no flash/OTP/Si/power changes.

2026-12-04 SOAK17 physical controller PASS on unchanged buffer16 image: known-rate control plus16x20s windows, each of8 virtual endpoints twice serving as analyzer with the other7 generating concurrently. 4,134,144NIC data copies and391control replies; controller reports exact bytes/sequences/source/analyzer/NIC/kernel conservation, no loss/reorder/duplicate/kernel drops. KD09 restored with fresh all3 links;12temporaryhostactions reversed and two fresh configuration checks passed; leases released. Windows include drain/idle tails: no continuous line-rate, max-throughput or standalone coldboot qualification. Independent fullraw review submitted to S10 viaHP as GRAVIQ-KD11-SOAK-RAW-001/job20261204T173552Z-471ae09f; final independent signoff pending. Evidence: evidence/kd11-soak-native-load-v1-20261204/.

2026-12-04 SOAK17 final independent raw signoff PASS: S10 job20261204T173552Z-471ae09f replayed every one of4,134,144 uncompressed records and391control replies, exact headers/payloads/run/sequence/source conservation, all8analyzers twice. Actual task51.72s/exit0; all original allowlisted S10 input hashes equal staged manifest. Result+CPU-hours/peakRAM/accounting collected. Prior pending raw review is complete. RAMP5 remains a separate qualification; current shared board ownership follows pqc-coordination and HARDWARE_STATE.

2026-12-04 RAMP5 stopped, recovery PASS. S10 independent raw diagnostic validates344064NICrecords/92replies overfourexecutedstages; first3configuredwire81/162/324Mbpsconserveallendpoints. At648Mbps allthreeNICsreceivethefull7x4096framesexactly with0kerneldrops, but virtualanalyzer7 reports24860good/3812gaps/incomplete; allsource_last4096. 810MbpsstageNOT_RUN; wholetrialFAILretained. KD09+hostconfigurationrestored andleasesreleased. StaticactualRTL8bitTX/constantvirtualready1+qualified15nsclock boundsanalyzer7at533.33Mbpsbeforeframing; observedinternal-onlylossisconsistentwithslowvirtualoutput saturation, notanexactloss-causeproof. Nextoffline nativequeue/slowoutputreproductionbeforeanynewhardwaretrial. No thresholdwaiver/blindretry/physicalfaultworkaround. Rawdiagnostic: evidence/kd11-ramp-stopped-raw-review-s10-v1-20261204/artifacts/review.json.

2026-12-04 slow-output reproduction running on S10, job20261204T191709Z-beff85f2. Compilation and mixed-language elaboration completed; snapshot executing14ms. Fourcases with32frames/source: (period25000,sink15ns),(12500,15ns),(12500,8ns),(12500,30ns). All241 frozen qualified inputs unchanged; actual generator/ethernet_port/switch_core/16KiB queues/analyzer/vendor memory and XPM models. Direct queue overflow, source=input=output+drop conservation, independent exact payload/preamble/FCS and analyzer sequence gaps are mandatory gates. This shorter synthetic-phase experiment tests mechanism and controls, not exact4096frame physical launch replay. Bounded automatic collection includes actual exit/CPU-hours/peakRAM/logs and full input identities; no hardware admission or production RTL change.

2026-12-04 rate-plan correction: virtual lanes0..7 transfer8bits/cycle with qualified periods8/9/10/11/12/13/14/15ns (raw byte-clock ceilings1000/888.89/800/727.27/666.67/615.38/571.43/533.33Mbps). Three physical outputs use8ns. Configured offered wire demand includes8preamble+4FCS+12IFG bytes per1514byte frame. New rate_budget helper is a necessary feasibility gate only, pending S10 regression; it cannot establish burst-queue capacity or hardware success. Capacity8 plan prepared at16000cycles/4096frames/source,8rotating analyzers/688128NICcopies/184replies; every one of11 flood output demands is checked below its own byte-clock ceiling (maximum506.544Mbps). This avoids choosing a faster observed analyzer while silently oversubscribing other virtual outputs. No capacity8 hardware admission: native isolated-egress and budget results plus fresh controller regression still required.

2026-12-04 CAPACITY8 FINAL INDEPENDENT PHYSICAL PASS. Same qualified buffer16 bitc2c17f8f...;8rotating analyzers,7simultaneous sources,4096frames/source,16000generatorcycles,8x8s acquisition including drain tails. All688128NIC copies(229376unique sourceframes/1,041,825,792capturedL2bytes) and184control replies replayed independently onS10job20261204T210304Z-2ae4a808; exactbyte/header/sequence/source/analyzer/NIC/kernel conservation,0missing/invalid/duplicates/reorder/kernel drops. Configured aggregate wire demand perphysical output ranges461.686..506.544Mbps asselectedanalyzer/source clocks change; every11flood output belowownbyte-clockceiling. This is a finite verified operating point, not measured maximum/sustained line-rate or latency. Nativeisolatedegress4case proof supports overload mechanism, not full4096-frame physical phase replay. Original648MbpsRAMPfailure remains recorded; no error threshold waiver or RTLchange. KD09freshreadyversion9/error0/all3mask7+12hostundo+2configurationchecksPASS; allownleasesreleased/candidateNOTretained. Receipt: evidence/kd11-capacity8-native-load-v1-20261204/completion-receipt.json.
