# Panel-three diagnostic candidate

`gateware/panel_diagnostic.py` elaborates three independent true-1000BASE-X
LiteEth PCS/PMA endpoints, one common GTP PLL, and SYS from the direct OSC2
125 MHz reference. It sends idle symbols and drains received data; it has no
switch fabric, user frame TX, forwarding, CPU or channel-card output drivers.
Only refp/refn, three serial RX/TX pairs and UART TX are exposed.

TX_DISABLE initialization remains external via the already-qualified FTDI
operation. This candidate does not change I2C, reset/power expanders or clocks.
It cannot establish autonomous startup of the final product.

After 2^20 SYS cycles, the PHY reset request releases. Three link-up levels
cross independently through Migen synchronizers to SYS. UART snapshots these
levels; the three bits are independent statuses, not a correlated state bus.
At 125 MHz UART is approximately 115207 baud (divisor1085), 8N1. One packet
per second: 4b 44 01 SEQ LINKS XOR. LINKS bits0..2 represent SFP0..2; XOR is
XOR of the preceding five bytes. SEQ wraps at256. No remote UART commands.

Waveform simulation covers three UART divisors, three consecutive packets each,
start/data/stop bits, sequence, checksum and input changes during transmission.
The test initially stopped before the third packet completed; extending its
observation window resolved that test-harness error without changing RTL.

This is NOT board-qualified. Before hardware: freeze inputs, synthesize, apply
CAD-derived pin/clock constraints, verify recovered clocks and CDC/timing,
simulate reset/admission, and verify physical FPGA identity. Exact module
1000BASE-X versus SGMII compatibility is unresolved. Only after these gates may
a bounded shared-lock SRAM diagnostic be considered; no flash programming.

Version2 uses the project's CDC-repaired local PMA, with registered link
source levels before synchronization. Initial version used the upstream PMA;
its synthesis/route is superseded. V2 inputs are frozen separately under
evidence/panel3-diagnostic-v2/source_snapshot. UART output maxdelay explicitly
starts at ref125; the initial missing-source Tcl error is retained as a failed
attempt, never timing PASS.

V1/V2 placement failed the dedicated PLL-to-BUFH clock-region rule. V3 uses
BUFG for TX/RX user clocks; it must pass actual placement and clock-resource
checks. No CLOCK_DEDICATED_ROUTE override is used. Startup counter reset is
asserted for2^20-1 sampled cycles and saturates; small-width simulations cover
release and non-retriggering, not PLL behavior or oscillator loss.
