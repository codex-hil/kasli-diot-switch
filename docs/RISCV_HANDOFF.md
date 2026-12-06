# RISC-V integration handoff — 2026-12-06

## Baseline and scope

This repository is a current-source snapshot of the Kasli DIOT L2 switch research prototype, prepared for a separate RISC-V integration thread. It preserves upstream notices and pinned dependencies. AI implemented and exercised the project under owner direction; it includes adapted third-party IP, not exclusively AI-originated IP.

The hardware-qualified KD11 configuration has eight virtual generator/analyzer endpoints (0–7), three physical SFP lanes (8–10), 16 KiB output queues and a disabled CPU port. This does **not** qualify eight physical DIOT links. The future 8-DIOT + 3-SFP + CPU deployment is a separate target.

## Where to integrate

- `rtl/switch_system.vhd`: generic packet fabric; P external ports plus CPU index P. For P=11 the CPU is index/administrative bit 11.
- `rtl/cpu_port.vhd`: 8-bit VALID/READY/LAST packet streams in the system clock domain, without preamble/FCS; ingress also has an error/abort signal. Preserve stable data/VALID/LAST through stalls. The adapter handles padding and FCS.
- `rtl/kd11_switch_system.vhd`: current diagnostic composition ties CPU injection low, consumes CPU output and uses DEFAULT_PORT_MASK=0x000007FF. Add a separate SoC wrapper rather than treating this disabled binding as an existing RISC-V connection.
- `rtl/register_interface.vhd` and `INTEGRATION_GUIDE.md`: Wishbone Classic, 32-bit data, four byte selects, 18-bit WORD address; byte offset = word address * 4. Device3/register0 is byte offset 0x3000. No pipelined Wishbone support; honor ACK/ERR and request release.
- Packet DMA/SRAM MAC, interrupts, cache coherency, software ABI, driver and RISC-V memory-map placement remain to be designed. CSR access alone does not carry packets.

First select the actual RISC-V SoC, clock/reset plan and available bus. Connect Wishbone management independently from packet RX/TX. Establish bounded host queues and descriptor ownership before DMA. Do not assign arbitrary physical MMIO addresses or assume Linux/cache coherence.

## Required validation after integration

Check bus errors/timeouts/byte enables, reset and clock-domain crossings, packet length/FCS ownership, host stalls, RX overflow, CPU injection, CPU-directed forwarding and physical forwarding while the CPU is stalled or reset. Then synthesize, implement, re-audit timing/CDC and perform bounded physical tests under shared hardware leases. Existing qualification applies only to the baseline, not the modified SoC.

Heavy builds and HDL regressions default to validated S10/Płock via HP queue; read workspace routing instructions before dispatch and preserve source hashes, actual runtime/accounting, logs and exit codes. New jobs require activity_description and activity_category. Makefile targets are technical recipes, not permission to run heavy jobs locally.

## Evidence and retained hardware

SOAK17 + CAPACITY8 passed independent raw replay: 4,822,272 NIC frame copies (1,607,424 unique broadcasts, three copies). CAPACITY8 configured offered demand is 461.686–506.544 Mb/s per physical output. This is not maximum or sustained line-rate qualification. Earlier 648 Mb/s trial failed at the slow virtual output (3,812 gaps), while physical NIC delivery was complete.

Qualified bit SHA-256: c2c17f8f1c985d1f4bb54b1fdc13d40f76995eb4d8af4b27c77474f89e9b21f8. Bitstreams and raw captures remain in the laboratory workspace; this repository contains summaries only. Historical evidence links may refer to that larger workspace.

Last documented retained image is KD09 golden, not KD11; hardware state must be freshly checked under canonical leases. No flash/OTP/Si/power/cold-boot authorization follows from this handoff. Do not rerun consumed one-attempt hardware workspaces.

## Dependencies and provenance

`sources.lock.json`, `toolchains.lock.json`, `requirements-gateware.lock.txt`, `NOTICE.md` and `LICENSES/` define provenance. `reference/` is deliberately excluded. Fetch exact upstream commits into a separate checkout; inspect `scripts/fetch_sources.py` before using it (new --no-checkout clones may not yet have a resolvable HEAD). Do not regenerate adapted files blindly: the retained adapters include qualified local changes.

`SOURCE_EXPORT.json` records SHA-256 values of the exported laboratory source snapshot before adding this handoff and repository-facing README. Original laboratory Git history and unrelated uncommitted artifacts remain untouched.
