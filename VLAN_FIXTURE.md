# VLAN fixture for Kasli DIOT

Status2026-10-20: **OFFLINE_PLAN_ONLY; HARDWARE_NOT_RUN**.
Target:11 physical ports (DIOT1..8,SFP0..2), one internal CPU port.
SFP3 remains excluded. This fixture tests physical forwarding; it does not
exercise the logical CPU port. No FPGA, NIC or external switch was configured.

The user has EKF chassis, Raspberry Pi and Ethernet cards tentatively identified
as Intel I210. Exact EKF CPU, PCIe topology, external switch and module identities
remain unknown. Existing Linux/RISC-V and ESPHome projects are unchanged.

## Connections and isolation

For each selected DUT port, assign a distinct VLAN containing exactly:

- The EKF uplink as a tagged member.
- One external-switch access port, connected to that DUT port, untagged.

All test VLANs must be tagged on the trunk. Use an unused native/PVID4094 with no
DUT access member; do not place a tested VLAN there. Disable inter-VLAN routing
in the fixture and host bridging/forwarding between test VLANs. Vendor-specific
configuration and physical port names depend on the actual switch and are not
guessed by the planner. The FPGA's own VLAN support remains disabled.

```mermaid
flowchart LR
  H["EKF: distinct tagged test streams"] <--> T["External switch: tagged trunk"]
  T <--> A["VLAN101 access, no tag"]
  T <--> B["VLAN102 access, no tag"]
  A <--> P1["Kasli input/output A"]
  B <--> P2["Kasli input/output B"]
  P1 <--> F["FPGA bridge under test"]
  F <--> P2
```

A frame sent on VLAN101 enters DUT A. If the FPGA forwards it through B, it
returns on VLAN102. With the specified isolation, the external switch cannot
forward directly between those VLANs. Received VLAN is the observation of DUT
egress; frame source/run/sequence and content independently identify the packet.

Use a unique source MAC per DUT ingress. Warm up learning separately, then run a
permutation: each ingress targets the next port's learned MAC, wrapping at the
last port. Do not bridge the host VLANs to create a return path. An intentionally
recirculating packet loop is not part of this plan.

The host must accept all configured test destination MACs and correctly recover
VLAN identity, including when NIC VLAN offload removes a tag into metadata.
Record VLAN filtering, promiscuous/filter state, offloads, flow control and
external-switch storm-control/QoS settings. Unrecorded fixture throttling can
masquerade as an FPGA throughput limit or conceal overload.

## Offline planner

```sh
python3 scripts/plan_vlan_fixture.py --connectors SFP0 SFP1 --trunk-gbps 1
python3 scripts/plan_vlan_fixture.py --trunk-gbps 1 --output my-fixture-plan.json
python3 scripts/plan_vlan_fixture.py --trunk-gbps 10
```

The default selects all11 accepted physical ports. A subset preserves the actual
DUT indices: SFP0/SFP1 are8/9, not0/1. Each plan leaves actual switch ports,
switch model and EKF interface unset. Output contains only a proposed topology,
MAC/VLAN mapping and arithmetic budgets; it applies no configuration and sends
no packets. Specifying a speed does not establish that the equipment has it.

Committed examples:
[2 SFP/1Gb trunk](evidence/vlan-fixture-2-sfp-1g-plan.json),
[11 ports/1Gb trunk](evidence/vlan-fixture-11-port-1g-plan.json).

## Wire-rate budget, not measured performance

Frame sizes below include the untagged FCS. The planned fixed-payload generator
inserts a4-byte802.1Q tag without shortening existing padding. It therefore
carries a68-byte frame on the trunk for a64-byte frame on the DUT access link.
Preamble/SFD and IFG add20 byte-times on both links.

For untagged size L and N simultaneous1Gb/s DUT inputs:

- DUT line rate is1e9 / (8*(L+20)) frames/s per port.
- Required trunk rate in each direction for a unicast permutation is
  N*1e9*(L+24)/(L+20) bit/s.
- This is only a link-capacity condition. Host generation, reception/validation,
  PCIe links and the external switch must be measured separately.

At L=64,N=11:16.369 million frames/s and **11.524Gb/s per trunk direction**.
At L=1518,N=11:approximately11.029Gb/s per trunk direction.

| Trunk each direction | Consequence for the fixed-size64-byte workload |
|---|---|
| 1Gb/s | Functional tests and limited offered load; even one DUT ingress cannot reach exactly1Gb/s because the trunk adds tag overhead |
| 10Gb/s | Bandwidth permits up to9 simultaneously saturated DUT ingresses; not all11 |
| 25Gb/s | Bandwidth permits all11; no CPU/packet-rate performance guarantee follows |

These are calculated limits, not measurements or a recommendation to purchase
additional equipment. Different padding/tag-offload behavior must be recorded
and the actual transmitted sizes used in the formula.

Flooding needs a separate receive budget. One input replicated to N-1 physical
outputs produces N-1 returned tagged frames. For11 ports and a1Gb/s trunk, the
maximum broadcast source wire rate imposed by that trunk's RX bandwidth is
approximately95.45Mb/s at64 bytes, before any other traffic. A test above that
rate can drop in the external switch even if the FPGA is correct. CPU copies do
not cross this physical trunk and are outside the fixture's measurement.

## EKF PCIe inventory

On the actual EKF Linux host, select only the intended physical test interfaces:

```sh
python3 scripts/collect_ekf_inventory.py
python3 scripts/collect_ekf_inventory.py enp1s0 enp2s0 --output ekf-inventory.json
```

Names are examples. The read-only collector records CPU, lspci topology, NIC
settings/counters, endpoint link speed/width, every upstream PCI bridge and
shared ancestors between selected NICs. This distinguishes several independent
I210 endpoints behind a shared PCIe link from a genuinely independent aggregate
path. It does not declare throughput PASS based on nominal PCIe speed alone.
Missing sysfs fields/tools are preserved as unavailable, not fabricated.
A shared chipset/DMI/SoC fabric may not be exposed as a common PCI bridge:
absence of shared visible ancestry is not proof of independent aggregate
bandwidth. USB/virtual interfaces are not labeled as direct PCI NIC endpoints.

## Qualification order and limitations

1. Confirm the actual switch supports this isolation and assign physical ports.
2. Baseline the host and external switch without the FPGA, using documented
   loop/pair wiring; prove VLAN/sequence correctness and fixture capacity.
3. Prepare and qualify the board-safe FPGA top, pinout, clock/reset/I2C/SFP startup
   and bounded load/test/restore wrapper for the specific DIOT specimen.
4. Run a low-rate two-port known-unicast test with exact byte/sequence checks.
5. Add unknown/broadcast/multicast, link recovery and independently budgeted
   congestion. Increase offered load only within the measured fixture capacity.
6. Use actual switch ingress/egress/CRC/drop/pause counters and NIC counters to
   localize losses, then drain queues before comparing counts.

The external switch checks/regenerates FCS across its forwarding/tagging path.
A correct host payload does not directly measure the DUT's original wire FCS;
include the external switch's DUT-facing CRC/error counters. Ordinary NICs are
not assumed to transmit deliberately bad FCS. Do not infer FPGA latency from
unsynchronized software timestamps through the extra switch buffers.

No current prototype bitstream is board-safe. Positive internal routing/CDC
results do not remove that entry gate. Do not use another Kasli's identity or
lock: the shared KASLI01 lease alone is not proof that it is this DIOT board.
See HARDWARE_TEST_PLAN.md and HARDWARE_AUDIT.md before physical actions.

Offline regression: `python3 scripts/test_fixture_planning.py`.
[9 tests pass](evidence/fixture-planning-tests-2026-10-20.log): isolation/ring,
actual connector indices, tag overhead, flood amplification, invalid settings,
upstream PCIe sharing and missing/virtual-device handling. This does not measure
an EKF, I210, RPi, external switch or FPGA.
