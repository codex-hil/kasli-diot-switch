# RX spacing platform observations — offline source review

No board access or candidate image is implied. Current retained image is KD08.

`gateware/panel_diagnostic.py` derives link_tx in each PCS TX domain, then uses
MultiReg into the RX domain for rxenabled. If RX clock stops, this RX-domain
copy can retain its previous high value. Therefore `not rx_enabled` alone cannot
prove immediate invalidation across a source clock loss. The new trailing reset
observation must be wired and its semantics recorded before hardware qualification.

The current shared PMA source provides distinguishable internal observations:
- `rx_init.rx_reset` is a SYS-domain GTP RX-reset request, combined with global
  PHY reset to drive GTRXRESET. It is a request/control value, not measured
  RXRESETDONE or proof of PMA reset completion.
- `rx_cm_reset` is SYS-registered from CDR bootstrap state; it drives the RX PLL's
  reset. `shared_pma.py` creates the full RX clock domain with `with_reset=True`.
- The pinned LiteX `xilinx_common.py:create_clkout` attaches an
  AsyncResetSynchronizer to that domain from `~self.locked` when with_reset is
  true. A read-only ResetSignal for the mapped eth_rx domain is therefore a
  candidate clock-domain reset observation, distinct from PCS.restart (TX-domain).

A platform candidate should expose the appropriate existing reset/request/domain
observations only as taps; it must not back-drive GTRXRESET, PLL reset or reset
sequencers. Verify exact generated Verilog/netlist fanout and clock domains, pulse
width and stopped-clock behavior before using it to interpret interval history.
No tap assignment is made merely by naming it "RX reset". Domain reset observation
is not an analog clock-loss measurement or proof of physical reset completion.

Remaining integration: select and test the exact observation, extend telemetry
with an explicit version and validity/epoch handling, qualify complete PCS/GTP/
clock/reset constraints and implementation, then perform a bounded leased test.
No changes to clocks, PMA reset sequencing, UART schema or current hardware were
made by this source review.

2026-10-25 optional panel adapter integration (baseline3c081ec + pinned source):
`with_rx_spacing=False` by default; CLI `--rx-spacing` requires explicit trace
mode (thus existing TX progress/reject/overflow dependencies and W8 validation).
Output directory includes `-kd09-rxspacing`; old KD08 output paths unchanged.
Only enabled mode selects PanelRxSpacingPipeline and sets trailing switch_system
RX_SPACING_DIAGNOSTICS plus3passive observations, in physical port index order:
`ResetSignal(pN_eth_rx) OR phyN.pma.rx_init.rx_reset OR global startup reset`.
No observation drives PHY reset, restart, PLL reset or a forwarding control.

Generated graph audit in evidence/kd09-platform-v1-2026-10-25/audit.json verifies
all3expressions and their sole consumption at switch_system RX observation input;
recovered-domain reset is the output of the corresponding second FDPE stage
clocked by pN_eth_rx_clk, asynchronously preset from inverted corresponding RX
PLL LOCKED.6PLL/3GTP/common primitive blocks are byte-identical to prior KD08,
and default-OFF generated Verilog is byte-identical to baseline3c081ec. This is
source graph/compatibility evidence only, not routed reset fanout/CE/CDC proof.

Semantics remain domain-reset plus reset-request observation. Not physical
RXRESETDONE, analog CDR lock measurement, zero-latency clock-loss detection or
a measured bound on PLL LOCKED deassertion. The existing source monitor's async
invalidation and synchronized event quarantine handle observed resets; their
functional clockstop tests do not qualify pulse widths, glitches or MTBF on PCB.
Full3SFP PCS/GTP/core/KD09 synthesis and implementation prepared as an independent
frozen candidate; no bitstream generated or hardware load authorized by its logs
alone. Full physical reset/CDC/timing/resource review and updated live host
capture/harness deadlines remain necessary before deployment.
