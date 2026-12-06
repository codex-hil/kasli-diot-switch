# FPGA Ethernet switch survey

Audit date: 2026-10-18. Target: Kasli DIOT v1.0, XC7A200T-3FFG1156C.
This is a source audit and a reproducible local benchmark, not a declaration that
a 12-port product has passed. Exact downloaded revisions and commit dates are in
[sources.lock.json](sources.lock.json). No new switching fabric was written.

## Decision gates

1. Inspect actual HDL, licensing and tests, not project names or star counts.
2. Compare three candidate switch implementations: SatCat5, mcjtag and Corundum.
   Corundum is a useful architectural comparator but fails the broadcast gate.
   Measure `axis_ram_switch` additionally as a shared-memory building block.
3. Do not count fabric-only measurements as a complete 12×1000BASE-X subsystem.
4. Do not select a deployable winner until the complete subsystem fits and meets
   timing and the board audit permits the requested links.

The provisional functional preference is **SatCat5 fabric with LiteEth Artix-7
1000BASE-X ports**, subject to complete-subsystem measurement. mcjtag is smaller
in concept but its per-input receive/replay sequencing and 16-port padding must
be measured and tested; its byte datapath cannot simply be assumed nonblocking.
Corundum and AXI RAM switch require substantial missing Ethernet forwarding
functions. WRS is mature but carries more extraction and porting work.

**Hardware gate:** original PCB connectivity puts SFP3 GTP TX on module RD and
GTP RX on module TD. This is a direction swap, not P/N inversion. On the audited
unmodified layout the defensible candidate configuration is eight DIOT links
plus SFP0–2 (11 physical ports) plus CPU, pending backplane, clock and physical
qualification. Four SFP operation cannot be certified from the existing platform
file. See [HARDWARE_AUDIT.md](HARDWARE_AUDIT.md). No physical test was attempted.

## Comparison

“Generic” below means parameterizable RTL, not verified 13-port operation.
“Missing” is not interpreted as support. Resource measurements are linked in
[RESOURCE_COMPARISON.md](RESOURCE_COMPARISON.md), with exact scope exclusions.

| Project | License in inspected sources | L2 behavior | 12 physical + CPU | Interfaces / LiteEth integration | Storage and congestion | Standalone / dependencies |
|---|---|---|---|---|---|---|
| [SatCat5](https://github.com/the-aerospace-corporation/satcat5) | CERN-OHL-W v2 or later HDL; retain notices and comply with covered-source obligations when conveying products; inspect bundled software separately | Learning unicast, unknown flooding, broadcast, multicast; optional VLAN, IGMP, priority, PAUSE and PTP | `PORT_COUNT=13`; 64-entry FDB benchmark; throughput sized by `DATAPATH_BYTES`, not port count alone | `port_rx_m2s` byte stream includes FCS, last/write/error and independent RX clock; TX valid/ready byte stream includes FCS. LiteEth usually strips/checks FCS, so an explicit contract or GMII boundary is required | Per-port packet input/output FIFOs, shared wider scheduler/MAC pipeline, bounded queues, frame commit/revert on errors or overflow; output congestion can drop independently | HDL-only forwarding; ConfigBus optional; portable core with platform primitive implementations; use **only 7-series** primitives for Artix |
| [mcjtag eth_switch](https://github.com/mcjtag/eth_switch) | MIT, source and HDL notices | Dynamic or static FDB, unknown flooding and broadcast; no IGMP or VLAN policy; multicast beyond broadcast requires verification | Power-of-two `PORT_NUM`; use 16 slots with unused ports safely terminated, not native 13 assumed | 8-bit AXIS per port, no bad-frame tuser; optional in-core CRC expects FCS. LiteEth adapter must reconcile FCS and nonbackpressurable wire RX | Whole-frame input buffering, replay for flooding, shared dual-query CAM and round-robin output interconnect. Input FSM alternates receiving/checking/forwarding: sustained back-to-back RX is a serious throughput concern | No CPU necessary; technology-neutral RTL/inferred memories. Upstream CRC-enabled build has invalid named parameter; local one-line build repair recorded below |
| [Corundum ethernet-switch](https://github.com/corundum/ethernet-switch) | MIT notices in RTL, not inferred solely from absence of root LICENSE; dependency notices separately | Input `tdest` supplied externally; **no broadcast in README, no MAC learning/parser/FDB** | `RADIX=13` benchmark; IQ/VOQ/OQ alternatives. Number of stream ports does not make a complete L2 bridge | AXIS data/keep/last/id/dest/user. LiteEth adapter straightforward at byte/word level but routing classification is absent | IQ, VOQ (N² FIFOs), OQ and CICQ prototypes; per-output arbiters; ready backpressure. Default VOQ FIFO is 100 cycles, non-frame mode, drop disabled; cannot directly attach wire RX and promise CRC filtering | Fabric operates without OS; requires external MAC/PCS, frame validation, learning, multicast replication and drop control |
| [CERN WRS](https://gitlab.com/ohwr/project/wr-switch-hdl) | Current switch RTL CERN-OHL-W-2.0+; manifests LGPL-2.1-or-later; general-cores includes Solderpad and other file-level licenses. Not one blanket license | Full L2 switch with separate RTU learning/lookup/VLAN and priorities/multicast port masks | Generic number of ports; original 18-port Virtex-6 design is not an Artix resource measurement | WR Fabric is pipelined Wishbone-like **frame** bus with metadata/status, not LiteEth stream or CSR Wishbone. Separate management Wishbone interface | Shared paged/multiported packet memory, linked-list allocation/free, per-output priority queues, arbitration and shaping. Multicast reference/free semantics must be retained | Fabric datapath can run without SoftPLL/PTP. Endpoint/RTU management and boot defaults require extraction. Vendor RAM/old NGC and original clocks constrain direct reuse |
| [LiteEth](https://github.com/enjoy-digital/liteeth) | BSD-2-Clause default, inspect third-party notices | MAC/PCS, protocol frontends and UDP crossbar; **not an Ethernet learning switch** | Can instantiate multiple ports subject to GTP/clock placement; no 13-port L2 switch top | Native Migen/LiteX stream; Artix-7 BASE-X and separate SGMII behavior; direct GMII/stream integration choices | Stream MAC avoids CPU packet SRAM; async clock crossing and whole-frame validation buffers still needed; disabling every FIFO is unsafe | MAC/PCS do not need Linux or CPU. Python elaboration uses Migen/LiteX, not runtime software |
| [verilog-axis](https://github.com/alexforencich/verilog-axis) `axis_ram_switch` | MIT per-file; preserve notices | Frame-aware `tdest` routing, not learning/broadcast/multicast Ethernet semantics | Arbitrary S/M counts; benchmark 13×13 | AXIS with bad-frame tuser, keep and last. Adapter alone does not add FDB or replication | Time-shared wide RAM, per-input frame/command queues, round-robin read/write arbitration. SPEEDUP controls width; bad/full-frame drop options | CPU-free, portable inferred RAM. Repository superseded by Taxi; useful baseline, not complete switch |
| [Taxi](https://github.com/fpganinja/taxi) | CERN-OHL-S-2.0 for relevant current RTL; stronger reciprocal scope than MIT, check selected version/files | Modern AXI/Ethernet building blocks; a MAC or AXIS switch is not automatically a learning bridge | Generic components; no qualified Kasli 13-port top established in this audit | SystemVerilog interfaces, stream components and 1G/BASE-X support; GT wrappers must match Artix, not UltraScale-only wrappers | FIFOs/stream switch components; policy and multicast need assembly | HDL-only components. Excluded from first benchmark because it does not replace missing complete L2 control and requires separate license/integration evaluation |
| [RedSwitch](https://github.com/TorresA/RedSwitch) | No blanket grant established from root README; source/vendor licenses require inventory before redistribution | Paper describes PRP, VLAN and hash-based forwarding; derived from REF Switch | Published implementation is not verified at 13 ports on this target | Legacy board/MAC/IP interfaces, not direct LiteEth | Legacy generated RX/TX FIFO IP and packet forwarding pipeline; generated `.ngc` files are not portable Artix RTL | Software/board dependencies and legacy Xilinx IP need replacement; not a ready standalone Artix candidate |
| [OpenCores esoc](https://opencores.org/projects/esoc) | Unresolved from accessible material; do not assume LGPL from site membership | Historical configurable address learning/aging described in project document | No verified 13-port source configuration | Legacy interfaces, no demonstrated LiteEth adapter | Historical switch architecture; no validated Artix congestion implementation retrieved | Landing page fetch failed; historical [document](https://opencores.org/websvn/filedetails?path=%2Fesoc%2Ftrunk%2FDocumentation%2FeSoc_pb_71022001.pdf&repname=esoc) is not a reproducible current core |
| [OpenCores srdy-drdy](https://opencores.org/projects/srdydrdy_lib) | Site says “Others”; inspect actual files before use | Library includes bridge example; not certified modern 13-port GbE bridge | No qualified configuration identified | srdy/drdy backpressure; adapter needed | Buffer/arbitration components, not a complete specification | Page reports last SVN update 2012-05-11; not selected over actively tested complete HDL |

## Source development and tests

Use commit timestamps in `sources.lock.json` instead of web crawl dates. A shallow
clone timestamp does not prove maintenance frequency. At the inspected heads:

- SatCat5: release 2.9.0, 2026-03-20; 122 VHDL `*tb*` files, including
  `switch_core_tb`, `switch_dual_tb`, packet FIFO, MAC lookup and frame-check
  tests, plus software tests. Local simulation results are separate below.
- mcjtag: 2023-10-18; no top-level automated testbench in the downloaded repo.
  HDL helpers are embedded in its five files (the initial dependency suspicion
  was incorrect). Enabling CRC fails because `frame_fcs` has no `DATA_WIDTH`
  generic. `adapters/mcjtag/crc-parameter.patch` removes only that nonexistent
  override and keeps fixed 8-bit CRC implementation unchanged. Repaired-build
  measurements are explicitly distinguished from upstream-as-is failure.
- Corundum: 2023-06-13; README explicitly calls it prototyping. Architecture
  tests and Python traffic/latency benchmark provided; pinned verilog-axis
  submodule supplies further tests. Test availability is not a local PASS.
- WRS: inspected proposed-master merge dated 2026-08-06; module simulations,
  testbench and synthesis projects available, plus pinned submodules. Existing
  hardware maturity does not validate extracted Artix fabric.
- LiteEth: inspected head 2026-10-15; tests include BASE-X PCS/PMAs, CRC, stream,
  MAC padding/bounds/CDC, packet boundaries and store-and-forward. Tests present
  do not prove RJ45 SFP compatibility for an unidentified module.
- AXI RAM switch: MyHDL testbench variants include different widths and port
  counts; this audit measures RTL, not author benchmark numbers.

## WRS extraction map

`modules/wrsw_swcore/{xswc_core,swc_core}.vhd` is the packet-memory and queueing
core. `xswc_input_block` / `xswc_output_block_new` connect WR Fabric streams to
memory. `mpm/`, `swc_multiport_linked_list`, page alloc/free modules and
`swc_alloc_resource_manager` implement memory ownership; `swc_ob_prio_queue`,
`swc_output_queue_scheduler`, transfer arbiter and traffic shaper implement
output servicing. `modules/wrsw_rtu` performs address lookup/learning and VLAN
policy, returning a destination mask/priority/drop response to the core.
Endpoint receive logic originates RTU requests. `ip_cores/wr-cores/modules/fabric`
defines frame-bus types. Endpoint PCS/MAC and timestamp facilities are in
`wr_endpoint`; mini-NIC supplies host connectivity. Wishbone slaves are separate
management endpoints. SoftPLL, PPS, timestamp association and CPU WR control
are not intrinsic to L2 packet RAM; removing them still leaves endpoint status,
RTU initialization and frame-error semantics to replace. In particular, tying
an RTU response to a constant does not produce a learning switch.

The original manifest includes a Virtex-6 `buggy_ram.ngc` synthesis binding and
a simulation-only model. It must not be silently counted as an Artix block RAM.
The generic non-native path and Artix general-cores bindings need explicit
selection and validation before a fair extracted-WRS benchmark. Porting the
whole WRS is not justified while SatCat5 offers a smaller integration surface.

## Academic and wider repository review

- [SmallSat 2020 SatCat5 publication](https://digitalcommons.usu.edu/smallsat/2020/all2020/174/)
  is an architectural reference; author power/resource figures are not local
  measurements of twelve GTPs. Verify title/link against SatCat5 README.
- [Hardware Communications: An Open-Source Ethernet Switch Implementing PRP](https://www.mdpi.com/2076-3417/15/7/3596)
  (2025) explains RedSwitch's REF-Switch origin, simulations and forwarding
  additions. Its PRP/IPv4 features are outside the requested minimal L2 scope.
- [Exploring Ethernet Switching Architectures for Area-Efficient Low-End Switches](https://lup.lub.lu.se/student-papers/search/publication/9133542)
  (2023) investigates shared-memory linked-list architecture; evidence for
  considering banked/shared memory, not proof it is smaller on this FPGA.
- [L2 Ethernet Switch VLSI Implementation](https://arxiv.org/abs/2512.10318)
  is an additional architectural lead; ASIC PPA cannot be translated to Artix
  LUT/BRAM measurements. Not selected without a validated portable top/test flow.
- [LiteX boards](https://github.com/litex-hub/litex-boards) and
  [LiteX](https://github.com/enjoy-digital/litex) provide integration infrastructure;
  Etherbone bridges and UDP crossbars are not Ethernet L2 learning switches.
- [fpga-network-stack](https://github.com/fpgasystems/fpga-network-stack) targets
  TCP/IP/RoCE at higher rates, not this standalone low-resource L2 problem.
- [open_ethernet_switch](https://github.com/GhlHub/open_ethernet_switch) uses a
  PS/DDR architecture; a PS-dependent design does not satisfy Artix standalone
  operation. Not credited with demonstrated 12-port throughput from estimates.

Searches covered GitHub, GitLab/OHWR, OpenCores, academic publication sites and
LiteX repositories, including learning switch, multiport bridge, lightweight L2,
AXIS crossbar, shared-memory switch and 1000BASE-X terms. No single search is
claimed exhaustive. Unverified licenses/functions remain explicit unknowns.

## Reproducibility and measurement limits

Run `vivado -mode batch -source scripts/benchmark.tcl -tclargs KIND N WIDTH`.
`KIND`: `satcat5_a7`, `mcjtag`, `corundum`, `axis_ram`.
All use Vivado 2025.2, `xc7a200tffg1156-3`; console logs and utilization/timing
reports are under `evidence/`. SatCat5 N=13 W=16 means 13 byte ports and a
128-bit shared core at 125 MHz (16 Gb/s raw). It does **not** mean a 16-bit core.
Corundum uses 8-bit per-port datapath; mcjtag uses 16 logical slots because of
its power-of-two restriction. AXI RAM benchmark uses 8-bit external streams
and SPEEDUP=16. These are disclosed architecture differences, not equal feature
sets. Core OOC implementation can show internal path feasibility, but top-level
unconstrained I/O paths and missing transceivers prevent board timing signoff.

An early SatCat5 run included multiple FPGA-family primitive implementations;
its results are invalid and excluded. The valid run uses only `7series_*.vhd`.
No result from an incomplete/failed build or black box counts as a measurement.

## Aging and defaults still requiring product integration

SatCat5 uses TCAM replacement (PLRU by default); this audit did not find a timed
per-entry FDB expiration engine in `mac_lookup`. Its scrub input must not be
misrepresented as timed MAC aging: it also services IGMP/timekeeping elsewhere.
Aging remains an integration/test requirement. mcjtag similarly has no qualified
timed aging in the inspected table code. WRS RTU maintenance and management
software must be examined when extracting standalone aging. None of these gaps
may be silently filled by assuming Linux runs a maintenance task.

## Measured local comparison (fabric scope only)

Vivado2025.2,XC7A200T-3FFG1156C,project `stage0-benchmark-v1`,125MHz OOC:

| Core/configuration | Synth LUT | FF | BRAM36 | Routed LUT | Setup WNS ns |
|---|---|---|---|---|---|
| SatCat5,13 byte ports,128-bit shared core | 19908 | 10720 | 26 | 17591 | +0.480 |
| mcjtag CRC repair,16 byte ports,64-entry CAM | 11756 | 10471 | 8.5 | 11787 | **−0.963** |
| Corundum VOQ,13 byte ports | 5460 | 5434 | 84.5 | 5318 | +2.436 |
| AXI RAM,13 byte ports,SPEEDUP16 | 15302 | 12467 | 14.5 | 15054 | +0.568 |

DSP use is0 in these fabric measurements. Sources/reports and full boundary
limitations are in RESOURCE_COMPARISON.md and TIMING_REPORT.md. No author PPA
figure has been substituted for a measurement on this part. None of these rows
includes the12-port PHY subsystem or qualifies the hard whole-subsystem50% gate.

## Prototype continuation

The measured comparison is complete and SatCat5 was selected for the prototype.
The separate rtl/ and gateware/ tree now connects it to LiteEth1000BASE-X PCS/GTP,
a CPU stream and Wishbone. Directed frame tests scale through12 physical inputs
plus CPU; complete-subsystem timing,hardware and SoC acceptance remain open.
See RESOURCE_COMPARISON.md,TEST_RESULTS.md and the exact local adaptation patches.
These follow-up results do not change the original benchmark source revisions.

## Accepted deployment update — 2026-10-18

SFP3 is explicitly excluded by the user. The selected target is now 11 physical
ports plus the internal CPU port. Stage0 twelve-physical-port comparison evidence
is retained. Current subsystem synthesis and measured FLOOD_ONLY comparison are
in RESOURCE_COMPARISON.md; acceptance requires the current full implementation,
not the earlier fabric-only report. The selected SatCat5/LiteEth architecture is
unchanged by this port-count decision.
