# Panel RX counter telemetry preparation

`gateware/panel_counter_poller.py` is a SYS-domain Wishbone master, not yet
connected to the board top or UART. `start` initiates one acquisition; `busy`
rejects new starts by ignoring them. `completed` pulses once on success or
bounded failure. `valid` qualifies the published batch. Data retains the
previous successful batch on a failure; valid becomes false, preventing stale
values from being presented as fresh.

Only device4 is accessed, with word addresses `(4 << 10) + 16*port + reg`.
For each physical port0..2 the reader saves the old generation, writes1 to
snapshot control, polls status, verifies a changed generation and count5,
then reads ten32-bit words. This also handles32-bit generation wrap. Control
writes request snapshots only; there are no forwarding/reset/power writes.

Each bank's low/high counter words come from its existing coherent mailbox.
The three banks are acquired sequentially, not at one global sampling edge.
The whole output batch publishes atomically after all reads succeed. No other
master may refresh these banks concurrently; the panel prototype currently has
no CPU/host Wishbone master. Final integration must arbitrate ownership.

RX counter order from switch_port_rx: checked EOF, PHY error cause, CRC error
cause, final revert, FIFO overflow. Checked EOF is not a valid-frame count.
CRC and PHY causes can both increment for one frame; final revert is counted
once. Do not sum cause counters and call that a dropped-frame total.

Error codes:1 Wishbone error,2 bounded timeout,3 unexpected counter count,
4 request-rejected status. Watchdog covers bus stalls and stale generation.
Tests use a delayed mock Wishbone responder and verify valid acquisition,
generation wrap, stale valid snapshots, missingACK, buserror, bad count,
rejection and absence of partial publication. Real CSR/RTL integration and
UART serialization remain pending. No FPGA resource or hardware claim yet.

Next: serialize bank generation/error/counter words with an explicitly versioned
UART protocol; simulate the full digital path with the real CSR slave, then
synthesize/route and acquire fresh physical counter snapshots around traffic.
Hold poller reset during the board startup reset and schedule acquisitions only
after startup. Final switch operation must not depend on the polling master.

## UART version2 and candidate integration

`panel_counter_telemetry.py` emits139-byte packets at115200baud/8N1:

| Bytes | Content |
|---|---|
|0..2|ASCII KD followed by version2|
|3|Packet sequence modulo256|
|4|Link mask, bits0..2|
|5|Bit7 snapshot valid; bits0..2 acquisition error; other bits0|
|6..17|Three32-bit bank generations, little-endian|
|18..137|Three banks of five64-bit counters, little-endian|
|138|XOR of preceding138bytes|

The packet holds all inputs at start; starts during transmission are ignored.
`decode_panel_counters.py` validates framing, checksum and flags and suppresses
counter values for invalid snapshots. This is a fixed diagnostic format, not a
management command interface or cryptographic integrity mechanism.

The `--switch --counters` candidate integrates the reset-gated poller and UART,
requests one acquisition per second and emits on completion, including errors.
Forwarding never waits for this reader. It accesses only snapshot requests,
with no link admission or forwarding policy changes. The earlier KD/version1
link-only protocol remains on the retained physical V2 switch image.

Validation separates three layers: poller with mock Wishbone responses, UART
waveform decoding, and existing real VHDL Wishbone/CSR/counter/mailbox tests.
These passed independently; this is not a mixed-HDL end-to-end simulation of
the new master plus real slave. Such integration and physical counter/traffic
conservation remain acceptance gates. Real slave test conserved399events.

Mixed-language integration now PASS in Vivado2025.2xsim: actual generated
Migen master plus real VHDL bridge/CSR/mailboxes, all15counter values conserved,
new generations verified, stopped source times out without publishing a partial
batch. Simulation timeout1000cycles; production1250000cycles. First attempt
failed because the disposable tool container lacked GCC; rerun used an ephemeral
build-essential installation and did not change the shared toolchain image.

Passive capture helper requires the inherited remote board lease, restores
terminal settings and checks packet continuity, validity and generation advance.
Streaming decoder tests cover USB read fragmentation, version1 bytes, corrupt
packets and resynchronization. Physical counter captures remain pending.
