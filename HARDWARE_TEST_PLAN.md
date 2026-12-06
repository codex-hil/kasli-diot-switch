# EKF direct-NIC qualification plan

Deployment: 8 DIOT + SFP0..2 = 11 physical 1 Gb/s full-duplex links, plus an
internal logical CPU/MAC port. SFP3 is excluded. Hardware tests are NOT_RUN.
Existing Linux/RISC-V and ESPHome projects remain unchanged.

The user offers an existing EKF cPCI-S computer with interchangeable PCIe Ethernet
cards. It currently runs Windows; Linux installation is possible. The user confirms that each available Ethernet port uses an Intel I210 on PCIe.
Exact card count/topology, lane widths and software baseline remain unverified. No new
card purchase or host OS installation has been performed by this project.

## Fixture and host baseline

Connect each DUT link to one dedicated EKF NIC port through the already available
compatible media/module. Record a cable-to-DUT-to-NIC map and module part numbers.
No external switch is required in the measured path. Do not assume any RJ45 SFP
accepts BASE-X: establish its host-side mode and forced/AN behavior first.

Before inserting the FPGA, cross-connect NIC ports directly in pairs and measure
simultaneous TX/RX on all available pairs. With eleven test ports, qualify each
port by rotating pairings, then test aggregate capacity using available extra
ports or an explicitly documented loopback fixture. A pairwise baseline alone
cannot prove the host's full aggregate capacity. Record:

- EKF CPU, memory, PCIe tree, negotiated link widths/speeds, NIC/driver/firmware.
- NUMA placement, queue count, CPU affinity and measured sustained TX/RX capacity.
- Hardware NIC error/drop counters, generator sequence/loss counts and run length.

A read-only collector is provided: `python3 scripts/collect_ekf_inventory.py`.
With no interface arguments it lists names and CPU/PCIe inventory. Then select
only test NICs, e.g. `python3 scripts/collect_ekf_inventory.py enp1s0 enp2s0`.
It records ethtool diagnostics without changing NIC configuration; missing tools
or unsupported queries are recorded explicitly.

Choose a raw-frame generator only after inventory confirms supported NICs. Use
independent streams with source, sequence and payload signatures; receive-side
validation must detect loss, duplicates, reordering, corruption and wrong-port
forwarding. Packet capture is diagnostic sampling, not the line-rate oracle.
Disable unintended OS bridging/routing on the dedicated test interfaces. Record
offload and flow-control settings so they cannot silently change the workload.

## Load matrix and expected outcomes

| Test | Traffic | Expected result |
|---|---|---|
| Learned independent pairs | Five bidirectional physical pairs; rotate the unused eleventh port | No loss at 1 Gb/s per participating direction after FDB warm-up |
| All physical outputs | Eleven-port permutation/ring with unique learned destinations | Every physical port concurrently receives and transmits 1 Gb/s |
| CPU destination/source | Directed host frames and CPU injection, then stalled CPU | Exact CPU delivery; unrelated physical forwarding remains independent |
| Unknown/broadcast/multicast | One ingress, then several concurrent ingresses | Correct replication excluding ingress and disabled ports; bounded overflow under excess offered load |
| Many-to-one | Two through ten sources target one output | Output bounded by 1 Gb/s, accounted drops, no corruption/duplicates, clean recovery |
| FLOOD_ONLY | Known and unknown destinations, blocked output/CPU | Same flood policy for both, bounded queues; no expectation of lossless aggregate flooding |
| Link/reset | Remove/reinsert link; reset under traffic | Disabled/down ports do not forward; clean return to configured defaults |
| Frame size/spacing | 64, 128, 256, 512, 1024, 1518 bytes including FCS, mixed sizes, minimum IFG | Correct content/FCS and expected forwarding at each size |

The default mask and exact physical ordering are recorded descriptively in
[TARGET_CONFIGURATION.json](TARGET_CONFIGURATION.json). The generator remains
explicitly parameterized; this JSON is not automatically applied to HDL.

At minimum-size Ethernet frames, 64 bytes plus 8-byte preamble/SFD plus 12-byte
IFG consume 84 byte-times. A 1 Gb/s port therefore accepts approximately
1,488,095 frames/s; eleven ingress ports require approximately 16,369,048
frames/s aggregate TX and corresponding receiver capacity for a permutation.
These are wire-rate calculations, not measured host or FPGA results. Application
payload throughput is smaller than 1 Gb/s.

Warm up the FDB separately from the measured known-unicast interval. Start with
short checked runs, then progress through 60-second and hour-long runs only when
short tests pass. Save exact duration, offered/received counts, queue occupancy
if available and counter snapshots before/after. Counter conservation must
account for in-flight packets, intentional replication and expected drops.
Do not infer microsecond latency from unsynchronized software timestamps;
accurate latency requires a documented timestamp method supported by the NICs.

Ordinary NICs generate FCS themselves. Deliberately bad FCS cannot be assumed
possible; CRC-negative coverage remains simulation-only until the selected
hardware explicitly supports transmitting erroneous FCS. Similar limits apply
to malformed preambles and precise IFG violations.

## Entry gates

Before programming Kasli: pass relevant simulations, obtain a safe platform top
with audited pins and clock/SFP/reset initialization, pass resource ceilings and
required timing/CDC checks. Current benchmark tops expose temporary CPU/Wishbone
I/O and are not programmable board releases. Hold the shared Kasli board lock
through any authorized load/reset/test/restoration sequence. Do not use other
projects' hardware or overwrite persistent flash as part of this plan.

No host OS, NIC configuration or board state has been changed by this document.

## Managed-switch VLAN fixture option — 2026-10-20

The user proposed an external VLAN-capable switch and tentatively identified
I210 NICs. [VLAN_FIXTURE.md](VLAN_FIXTURE.md) supplies a concrete isolation plan,
offline planner, tagged-wire budgets and read-only upstream PCIe collector.
It is an alternate fixture using existing equipment, not FPGA VLAN support.
A1Gb/s trunk cannot qualify all DUT ports at line rate. For the specified
fixed-payload64-byte test,11 saturated DUT inputs require11.524Gb/s in each
trunk direction; a10Gb/s trunk's bandwidth permits9. Broadcast replication
can overload the return trunk even at a much smaller source rate. All figures
are arithmetic limits, not hardware measurements.

No exact switch model, EKF CPU/PCIe inventory or qualified DIOT specimen/control
profile has been supplied. Specific switch configuration and hardware execution
remain pending those facts; the offline fixture tests do not close board gates.


## Confirmed available direct fixture

User confirms three usable Kasli panel SFP connections can receive RJ45 modules
and connect directly to EKF Intel I210 PCIe Ethernet ports. Logical assignment:

|DUT connector|Media|Host endpoint|
|---|---|---|
|SFP0|RJ45 SFP + cable|EKF I210 A|
|SFP1|RJ45 SFP + cable|EKF I210 B|
|SFP2|RJ45 SFP + cable|EKF I210 C|

This is three physical switch ports,not eleven; DIOT1..8 still need their module
fixture. Internal CPU port is logical and does not consume an SFP/I210 pair.
No external switch or VLAN trunk is needed for this direct three-link fixture.
Connector identities and actual cables must be recorded before a hardware run.

First qualify the EKF generator/receiver independently,including per-port small-
frame capacity,aggregate PCIe/shared upstream bandwidth and host drops. Then DUT
cases:each pair bidirectional;three-port ring A->B,B->C,C->A concurrently (each
DUT link RX/TX active);two sources into one sink with expected bounded drops;
broadcast/unknown-unicast replication and recovery. Report offered/received
frame counts,size,sequence errors and DUT/host drop counters separately. A test
of these three links cannot certify simultaneous11-port nonblocking capacity.

RJ45 SFP exact models remain missing. Verify host-side1000BASE-X support and
its forced/AN behavior rather than assuming copper negotiation implies BASE-X
compatibility or treating SGMII as equivalent. Current board-safe startup and
specimen identity gates remain unchanged; no physical connection/programming or
network probing was performed. Before accessing either board or EKF networking,
use the verified shared lock for every affected device; there is no assumed EKF
lock identity or authority to change its active configuration.


## Read-only EKF inventory confirmed

CODEX-HIL-STATION1(192.168.2.12) runs Ubuntu26.04.1LTS x86_64;no OS installation
needed.13physical Ethernet interfaces:12IntelI210(8086:1533),all currently down/
no carrier,and1IntelI219-LM(enp0s31f6),up1000Mb/s,left untouched. Thus three
I210 endpoints can be selected after cable-to-interface mapping; available NIC
count also supports later larger fixtures,without proving aggregate throughput.

USB cached enumeration sees26logical root hubs and three attached devices:
Logitech keyboard,USB optical mouse,SEGGER J-Link. No Kasli DIOT USB device was
visible. Logical USB2/USB3 buses are not a physical connector count; physical
external socket mapping remains unestablished. Booster J-Link was not opened.
Inventory used the registered shared EKF host lock,read-only sysfs/lspci only;
SSH exited and lease released. No interface,USB/JTAG device or runtime changed.
Summary evidence:ekf-station1-inventory.json. Credentials are not retained.

2026-10-21 user confirms Kasli DIOT USB and threeRJ45SFP links physically connected
to dedicated EKF NICs. Read-only locked inventory sees a new FTDI0403:6011 atUSB1-1,
four serial interfaces,factory descriptor/no serial. This is the user-identified
candidate,not a verified FPGA IDCODE/revision or the older locally attached
serial00001 unit. Do not reuse old serial00001 OpenOCD selector or runtime image.
All12I210 are adminUP but carrier0; management enp0s31f6 remains untouched. Absent
links before SFP/PCS initialization do not disprove cables or require user port
mapping. Resolve mapping after valid startup/link. J-Link was not opened.
Profile profiles/kasli_diot_sfp012.json records the reviewed masked startup plan,
not executed I2C writes. It preserves clock/reset/service-module controls and
keeps SFP3 disabled. Mux/expander family must be identified before register writes.


Current2026-10-21: physicalpanelPCS testPASS forSFP0..2; switchtrafficNOT_RUN.
Finite frame test runner: scripts/panel_frame_test.py. Dryrun is default;
execution requires explicit--execute,--lock-fd inheritedremoteboardlease,
andthreeinventoriedinterfaces enp21s0,enp23s0,enp25s0. All tests arelowrate,
withoutOSnetworkreconfiguration. Usercablereplug isexpected; recheckcarrier
beforethetest. ExactNIC-to-panelpermutation notneeded forpairwiseforwarding,
butmustbeestablished forportcountercorrelation. This finitecheckerdoesnot
measureline-rate orinjectbadEthernetFCS (I210normallygeneratesFCS).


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
