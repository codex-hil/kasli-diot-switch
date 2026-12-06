# IP core comparison

The complete source review, licenses, tests, limitations, links and selection
criteria are in [FPGA_SWITCH_SURVEY.md](FPGA_SWITCH_SURVEY.md).
Measurements are in [RESOURCE_COMPARISON.md](RESOURCE_COMPARISON.md).

SatCat5 is the provisional complete L2 fabric preference. LiteEth is the preferred
MAC/1000BASE-X PCS component, not a competing complete switch. mcjtag was measured
with a documented CRC instantiation repair; its timing/receive scheduling must
qualify before selection. Corundum and AXI RAM switch are measured architectural
baselines with missing Ethernet learning/broadcast semantics. WRS extraction map
is documented; full WRS was not imported as the product implementation.

No candidate is approved as a complete twelve-port subsystem within50% or as a
hardware-validated switch. The audited v1.0 board has independent physical gates.

## Selected-core prototype follow-up

SatCat5 plus LiteEth PCS/GTP is now instantiated in a separate gateware top.
The selection follows the measured Stage0 comparison; no replacement fabric
preceded it. Physical framing and FCS-free CPU streams use existing SatCat5
adapters. Wishbone exposes ConfigBus. The fabric runs without CPU software.
Minimal source patches reproduce/fix a simulator clock-delta issue and two
statistics defects; see adapters/satcat5 and TEST_RESULTS.md. PHY clock sharing
is recorded as a LiteEth PMA patch,not attributed to unmodified upstream.
Actual prototype synthesis is in RESOURCE_COMPARISON.md; successful frame
simulation does not substitute for full GTP/board timing and interoperability.

The accepted deployment is 11 physical plus CPU. Real 12+CPU synthesis shows
FLOOD_ONLY saving 2294 LUT and 1664 FF with unchanged 26 BRAM36. This saving does
not justify discarding learning when the learning subsystem meets the budget.
Local TCAM corrections also preserve host MAC moves and continuous updates;
focused failing/passing tests are recorded in TEST_RESULTS.md.

The CDC review added focused local SatCat5 Gray-FIFO, reset and watchdog fixes,
held-data statistics mailboxes and cell-level synchronizer attributes. The PMA
wrapper now transfers comma-alignment control into RXUSRCLK2's domain, and local
LiteX clock-manager subclasses annotate their first reset sampling stages.
These are documented local adaptations, not claims about unmodified upstream.
See CDC_REVIEW.md for reproduced failures, endpoint protocols and limitations.

RXER-v1 uses the existing SatCat5 CRC engine error sideband with matched latency
for explicit packet abort. The local frontend captures whole-frame PHY errors;
the adapted frame checker rejects them before FIFO commit even with valid FCS.
This does not replace the switching fabric or duplicate a CRC engine. Source
diffs, before/after tests and new implementation reports are in RX_ERROR_REVIEW.md.
