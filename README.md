# Kasli DIOT FPGA Ethernet switch

Research L2 Ethernet switch prototype for XC7A200TFFG1156-3, with hardware forwarding, virtual traffic generators/analyzers and Wishbone management. Built and tested by AI under human engineering direction, using attributed third-party IP.

**Current qualified checkpoint:** 8 virtual endpoints + 3 physical SFP ports, 16 KiB output queues, CPU disabled. The next integration target is a separate RISC-V SoC; no CPU packet DMA or driver is implemented yet.

## Start here

- [RISC-V integration handoff](docs/RISCV_HANDOFF.md): interfaces, missing components, validation and hardware constraints.
- [Integration contract](INTEGRATION_GUIDE.md): CPU stream framing and Wishbone registers.
- [Architecture](ARCHITECTURE.md) and [KD11 development history](docs/KD11_VIRTUAL_PORTS.md).
- [Laboratory checkpoint](docs/LAB_CHECKPOINT.md): detailed historical scope; some evidence stays in the laboratory archive.

## Hardware results

Two independently audited passing sessions verified **4,822,272 received frame copies**, representing 1,607,424 unique broadcast frames delivered to three physical ports, with zero observed missing frames, payload errors, duplicates or reordering. All eight virtual analyzers were exercised three times.

The latest finite trial passed at configured offered loads of **461.686–506.544 Mb/s per physical output**. These are configured operating points, not measured maximum throughput. At 648 Mb/s an earlier test failed on the slower virtual output; that failure remains recorded. Cold boot, persistent deployment, latency and RISC-V integration are unqualified.

See the [completion receipt](evidence/kd11-capacity8-native-load-v1-20261204/completion-receipt.json) and [independent review](evidence/kd11-capacity8-raw-review-s10-v1-20261204/artifacts/review.json).

![Hardware validation](evidence/linkedin-stats-20261205-en/01-validation-summary.png)

## Source and build scope

This repository exports current RTL, adapters, gateware generation, simulations, scripts, documentation, pinned dependency identities and selected result summaries. Tool installations, raw captures, generated checkpoints and bitstreams are excluded. Historical scripts can depend on laboratory-only evidence. Follow the handoff before fetching dependencies or invoking build recipes; new heavy builds belong on the validated remote worker.

## License

Project-authored material: CERN-OHL-W-2.0-or-later. See [LICENSE.txt](LICENSE.txt), [NOTICE.md](NOTICE.md) and [LICENSES](LICENSES) for third-party terms and attribution.
