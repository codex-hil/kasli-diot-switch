# Panel SFP startup sequencer prototype

Status:39 offline GHDL4.1.0 LLVM register-transaction tests PASS. No physical I2C
master,line waveforms,FPGA bitstream or board writes are implemented here.
This module is outside the benchmark RTL set and has no measured subsystem claim.

`sfp_startup.vhd` implements one bounded startup attempt independent of a CPU:

1. Select shared I2C mux channel3 (7-bit0x70,data0x08).
2. Probe each expander's MCP address0x20/0x21;only a NACK permits PCA fallback
   0x74/0x75. Timeout/transport errors fail immediately. Mixed assembly supported.
3. For MCP,read register0x05 before any expander write. In BANK1 this is IOCON
   with BANK bit7 set,so reject it. In BANK0 this is GPINTENB;bit7 used there also
   causes safe refusal (unsupported existing interrupt configuration). Then verify
   IOCON0x0a/0x0b agree with BANK bitclear. No IOCON write or implicit bank reset.
4. Read all four output latches and direction registers,not pin-input GPIO values.
5. Write all four latches with TX_DISABLE bit1 set. Then make only bit1 of each
   bank an output,preserving other directions and clock/control values.
6. Clear TX_DISABLE only on SFP0..2;SFP3 remains disabled. Set done only after
   every command completes successfully. Finish/fail are terminal until reset.

Register locations are checked against the
[Microchip MCP23017 datasheet](https://ww1.microchip.com/downloads/aemDocuments/documents/OTH/ProductDocuments/DataSheets/20001952C.pdf)
and [TI PCA9539 datasheet](https://www.ti.com/lit/ds/symlink/pca9539.pdf).
Board mux/address/bit wiring comes from audited CAD and the pinned ARTIQ DIOT
startup source recorded in profiles/kasli_diot_sfp012.json. Family probing does
not establish physical board identity or prove every address is the expected IC.

The transaction executor must share reset,hold responses until their valid edge,
and return OK/NACK/timeout/error distinctly. Commands are held under backpressure;
missing readiness or responses time out (default1250000cycles,10ms at125MHz).
A reset cancels the attempt;restarting requires coherent executor reset too.
This sequence does not reset FPGA/backplane/Si5324,write flash/OTP/FTDI EEPROM,
change CLK_SEL,configure service modules or implement PCS/GTP clock initialization.

Fail does **not** guarantee that earlier enable writes are undone if the bus
fails during the final enabling phase. All other forwarding/PCS enable logic
must remain gated until startup done;no automatic rollback/retry is invented for
a dead bus. Physical fault recovery and interface readiness remain integration
work. The pre-disable pass prevents ordinary direction-change glitches;it cannot
promise initial transmitter levels before the expander has been reached.

Run `python3 scripts/test_sfp_startup.py`. Four family combinations,27NACK command
positions,explicit transport timeout/error,missing response,bad IOCON BANK/alias,
request backpressure timeout,mid-attempt reset and a BANK1 model are covered.
The scoreboard checks masked writes,device/register restrictions,latch-before-
direction order,SFP3 exclusion,command stability and no retries after termination.
Log:evidence/sfp-startup-sequencer.log;input hashes:sfp-startup-inputs.json.
Next:attach an open-drain transaction executor and line-level I2C model,then a
board-safe three-panel-SFP top with exact pins/clocks/reset/CSR transport.
