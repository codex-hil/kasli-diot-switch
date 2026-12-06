# Kasli DIOT hardware audit

Date: 2026-10-18. Status: **SOURCE_AUDITED; 11_PHYSICAL_TARGET_SELECTED; BOARD_QUALIFICATION_OPEN**.
This audit describes v1.0 design commit
`2609c1268a8b262af480343df3c227239d1474a2`, not an assumed later PCB revision.
The fetched current upstream main points to that same design. Assembly variant,
serial number and any rework on a particular board have not been qualified here.

Accepted scope is now 8 DIOT + SFP0..2 + one internal CPU port. The user excluded
SFP3; its direction defect no longer blocks this port-count target. Startup,
physical media qualification and final board integration remain open.

## Sources and provenance

- [Original Altium PCB, schematics and license](https://github.com/sinara-hw/KASLI-DIOT/tree/2609c1268a8b262af480343df3c227239d1474a2).
  Inspect `FPGAGTP.SchDoc`, `SFP.SchDoc`, clock distribution/recovery sheets,
  connector sheets and `Kasli-DIOT.PCBDOC`.
- Existing gateware constraints:
  `/home/codex-hil/kasli-diot-bringup/sources/migen/migen/build/platforms/sinara/kasli_diot.py`,
  Migen commit `5baca04d2ec1b4abcbca396198bf801f79805655`;
  MiSoC target commit `d9fda6ea53058708dcc3dddc7c045946b4962424`;
  ARTIQ target commit `f8183412fad3ded6771c41545ff906a9fc80453b`.
  These are read-only inputs. Platform contains only four SFP GTP declarations;
  its DIOT LVDS connector mappings are **not** GTP mappings.
- Existing converted review schematic/PDF:
  `/home/codex-hil/kasli-diot-bringup/converted/kasli-diot/review/`.
  Converted hierarchical netlists can disconnect sheet labels; they are not the
  authority for routing. The original PCB pad/net database was independently
  parsed across series capacitors instead.
- [Machine-readable original-pad evidence](evidence/hardware-connectivity.json),
  [all PCB pads](evidence/pcb-pad-nets.json), SHA-256 and reproducer
  [audit_connectivity.py](scripts/audit_connectivity.py). Requires Python `olefile`.
  Existing bringup venv supplies it. Parser reused from the existing bringup
  read-only CAD audit tool; no board interface is opened.

## Device and budget

FPGA IC4 is **XC7A200T-3FFG1156C**, Vivado part `xc7a200tffg1156-3`:
134600 LUT, 269200 registers, 365 RAMB36 tiles (730 RAMB18), 740 DSP48E1,
16 GTP channels in four quads. Subsystem ceilings are 67300 LUT, 134600 FF,
182.5 RAMB36-equivalent (365 RAMB18), 370 DSP. GTP is a separate physical
allocation. Vivado utilization confirms device capacities; clock-site use and
feasible routing must be checked in the complete top, not by percentage alone.

## Serial lane mapping

Pins are in TXP/TXN/RXP/RXN order. Bank/lane is the package GTP bank, not a
claim about a placed GTPE2_CHANNEL X/Y site. All pairs shown preserve P/N
net naming; end-to-end peripheral/backplane polarity remains unqualified.

| Logical link | Bank/lane | TXP | TXN | RXP | RXN | PCB destination after capacitors |
|---|---|---|---|---|---|---|
| DIOT MGT1 | 213/0 | AN19 | AP19 | AL18 | AM18 | J14 A5/B5 TX, D5/E5 RX |
| DIOT MGT2 | 213/1 | AN21 | AP21 | AJ19 | AK19 | J33 A3/B3 TX, D3/E3 RX |
| DIOT MGT3 | 213/2 | AL22 | AM22 | AL20 | AM20 | J12 A1/B1 TX, D1/E1 RX |
| DIOT MGT4 | 213/3 | AN23 | AP23 | AJ21 | AK21 | J12 A3/B3 TX, D3/E3 RX |
| DIOT MGT5 | 216/0 | B23 | A23 | F21 | E21 | J12 A5/B5 TX, D5/E5 RX |
| DIOT MGT6 | 216/1 | D22 | C22 | D20 | C20 | J12 A7/B7 TX, D7/E7 RX |
| DIOT MGT7 | 216/2 | B21 | A21 | F19 | E19 | J31 A1/B1 TX, D1/E1 RX |
| DIOT MGT8 | 216/3 | B19 | A19 | D18 | C18 | J31 A3/B3 TX, D3/E3 RX |
| SFP0 | 113/0 | AN17 | AP17 | AJ17 | AK17 | J19 LB18/LB19 TD, LB13/LB12 RD |
| SFP1 | 113/1 | AN15 | AP15 | AL16 | AM16 | J19 LT18/LT19 TD, LT13/LT12 RD |
| SFP2 | 113/2 | AL14 | AM14 | AJ15 | AK15 | J19 RB18/RB19 TD, RB13/RB12 RD |
| SFP3 | 113/3 | AN13 | AP13 | AJ13 | AK13 | **J19 RT13/RT12 RD on FPGA TX; RT18/RT19 TD on FPGA RX** |

The remaining bank116 four lanes route to S0C/S1C/S2C/S3C, not extra front-panel
SFPs or substitute wiring to SFP3. A spare GTP cannot reroute an analog serial
output to a bonded GTP RX pin in fabric. MGT1–8 are PCB signal identities. Independently traced backplane revision
`23f3a08347a8720b953503a78f322ea19402d124` maps them respectively to
**Peripheral Slot1–8**. Central connector values are P1=J14,P2=J33,P4=J12,
P5=J31. On that backplane, controller TX arrives at peripheral J11.D5/E5
and controller RX at peripheral J11.A5/B5, preserving P/N. The repeated J11
designators are disambiguated by the Altium hierarchical slot sheet, not treated
as one connector. See [backplane pads](evidence/backplane-serial-pads.json) and
[audit_backplane.py](scripts/audit_backplane.py). This verifies that source
backplane, not an unidentified installed crate or module's BASE-X strapping.

### SFP3 direction defect

Original PCB trace: AN13 → C282 → `SFP3_RD_P` → J19.RT13;
AP13 → C283 → `SFP3_RD_N` → J19.RT12;
AJ13 → C284 → `SFP3_TD_P` → J19.RT18;
AK13 → C285 → `SFP3_TD_N` → J19.RT19.
An ordinary SFP drives RD and accepts TD. Thus this joins two outputs and two
inputs rather than forming a working link. Neither `TXPOLARITY` nor `RXPOLARITY`
changes direction. Passive electrical loopback can mask this defect; a genuine
module/remote-packet test is necessary. No physical confirmation or assertion
about an undocumented reworked assembly is made.

Under the no-PCB-modification rule, the maximum **candidate** requested connector
configuration supported by these files is 8 DIOT + 3 SFP = **11 physical links**,
plus an internal CPU port. This is an upper bound, not eleven qualified links.
Twelve independent physical 1000BASE-X ports on the requested connectors cannot
be signed off for the audited unmodified layout. A differently routed assembled
revision would need a new audit.

## Reference clocks

- OSC2: Si510 `510FBA125M000AAG`, 125 MHz, via C236/C237 to
  AG16/AH16, MGTREFCLK1 bank113. Existing gateware uses it for SFP Ethernet.
- AG14/AH14: bank113 MGTREFCLK0, `CK_GTP_P/N` cleaned-clock path.
- SI53312 IC1 distributes MGT reference pairs to bank213 AG20/AH20
  (C401/C402), bank216 H18/G18 (C5/C14), bank116 H16/G16 (C421/C479).
  This buffer selects sources using `CLK_SEL`, output enables using `OE`.
  Do not assume these outputs are 125 MHz at power-up just because OSC2 is.
- Bank213 alternate reference AG18/AH18 comes through C394/C395 from J5
  pins51/53 (`MGT_CLK_ext_P/N`). No new external clock is authorized/required.
- Fabric cdr pins R10/P10, cleaned fabric R6/R5, MCX P4/P3 and helper P5/N4
  are present in the platform. Recovered RX clocks belong to their own links;
  sharing a TX reference does not make independent RX data synchronous.

For autonomous startup the selected clock sources/enables and any programmable
oscillator/Si5324 settings need deterministic HDL initialization. Common TX user
clocks may be possible within compatible quad/clock-region rules; independent
RX domains require safe CDC. Twelve unmodified LiteEth PHY instances can consume
many BUFG/MMCM resources; count actual instances and check clock placement.
OOC stream-core clock counts do not validate the GTP clock network.

## Control, reset and startup

SFP detect (`MOD_PRESENT`), LOS, TX_FAULT, TX_DISABLE, rate select and module I2C
are carried through the FPGA I2C/control circuitry, not all directly exposed in
the platform's `sfp` pad object. Original PCB has all four `SFP_n.TX_DISABLE`
nets on J19, including RT3. The alternate assembly footprints are MCP23017(IC25/IC24) and PCA9539(IC29/IC28);
both appear in the CAD, so population must be identified. Pin-level mappings:

| Signal | SFP0 MCP/PCA | SFP1 MCP/PCA | SFP2 MCP/PCA | SFP3 MCP/PCA |
|---|---|---|---|---|
| TX_DISABLE | IC25.22 / IC29.5 | IC25.2 / IC29.14 | IC24.22 / IC28.5 | IC24.2 / IC28.14 |
| MOD_PRESENT | IC25.25 / IC29.8 | IC25.5 / IC29.17 | IC24.25 / IC28.8 | IC24.5 / IC28.17 |
| LOS | IC25.26 / IC29.9 | IC25.6 / IC29.18 | IC24.26 / IC28.9 | IC24.6 / IC28.18 |

`CLK_SEL` joins IC25.8 or alternative IC29.20. Address/bit mapping and boot values
still require the populated device and its register semantics before enabling
transmitters; this work has not treated
the simplified platform file as a complete controller.

Management I2C AP10/AP11, peripheral I2C AL5/AM5, monitoring AM7/AL8 and EEPROM
AN11/AM11 are defined. Backplane reset input/control AN4, PRST AP6, power button
AP8 and power-fail AN8 appear in gateware. Reset direction/defaults must follow
board circuitry, not the spelling of a net.
[Upstream reset issue #54](https://github.com/sinara-hw/KASLI-DIOT/issues/54)
records ambiguous v1.0 startup levels. Do not drive shared backplane reset from
an unaudited GPIO default.

**Independent standalone boot blocker:** original PCB `CFG_FCS` goes to P6;
dedicated configuration FCS_B Y27 has no net. This agrees with
[upstream issue #52](https://github.com/sinara-hw/KASLI-DIOT/issues/52).
A JTAG-loaded gateware image can operate without Linux, but unmodified v1.0 SPI
flash cold boot cannot be claimed. Do not equate SRAM-loaded standalone behavior
with autonomous power-on boot. No flash write or rework was performed.

## Ethernet interoperability gates

1. 1000BASE-X uses Clause37 link negotiation; SGMII carries different in-band
   status/AN semantics. Fixed 1 Gb/s external conversion does not make them the
   same protocol. Select BASE-X explicitly.
2. Test both Clause37 negotiation and deliberately forced mode with known partner
   configuration. Link-up is not proved by valid 8b10b code groups alone.
3. Verify CDR lock, invalid/disparity counts, reset sequencing, disconnect/relock,
   reference interruption and independent partner clocks with real traffic.
4. For RJ45 SFPs, identify exact model, host-side BASE-X versus SGMII mode,
   management registers and supported copper negotiation before configuration.
5. Identify the intended Realtek module IC and strapping. No model was supplied
   or unambiguously found in the audited central-board files. No 10/100 MAC/PHY
   mode is to be added in the central FPGA.

All five are **NOT_RUN on hardware** in this project. Existing IBERT bringup
[issue #43](https://github.com/sinara-hw/KASLI-DIOT/issues/43) is useful prior
signal-integrity evidence at another rate, not a 12-port Ethernet acceptance
result. No reset/JTAG/UART/network action was performed on any board.

## Prototype implementation boundary

New implementation experiments constrain the audited GTP channels,commons and
reference buffers; they do not validate copper SFP/Realtek compatibility or
actual simultaneous cabling. CPU/Wishbone/sys/reset remain logical prototype
boundaries,not assigned board I/O. No prototype bitstream was generated or
loaded; the existing projects/runtime were not changed. The SFP3 direction
swap still prevents12 independent physical links on the audited PCB. The flash
select defect separately affects unattended cold boot; JTAG-loaded standalone
gateware remains a possible11-link development path after the remaining gates.

## Accepted deployment scope — 2026-10-18

The user explicitly excluded SFP3. The deployment target is now 8 DIOT links,
SFP0..2 and one internal logical CPU/MAC interface: 11 physical + 1 logical.
No SFP3 lane, module or rework is required. The original 12-physical builds are
retained as resource comparisons. Upstream acknowledges the RX/TX swap in
[issue 57 comment](https://github.com/sinara-hw/KASLI-DIOT/issues/57#issuecomment-3311801816).
This resolves the port-count scope conflict; clock startup, reset, physical
qualification and safe platform constraints remain required.


### Physical FTDI initialization — 2026-10-21

Under shared EKF and Kasli leases, direct FTDI interface 2 I2C identified
PCA9539 expanders at 0x74/0x75. Masked, readback-verified TX_DISABLE writes
enabled SFP0–2 and retained SFP3 disabled. Service expander 0x76 and all
other writable bits were preserved; mux restored and bridge disabled on exit.
No FPGA programming, board reset or persistent-memory writes were performed.
All three module EEPROMs identify FS SFP-GE-T rev A, with valid base and
extended checksums. I210 carrier remains absent: module enable alone does
not establish a PCS/GTP link or verify 1000BASE-X versus SGMII compatibility.
Channel cards remain unidentified. In the audited original CAD, IC15 channel6
SDA/SCL have no endpoints beyond IC15 itself; historical diagnostic wiring
must not be assumed on this specimen. Do not infer missing cards from NACK
or change the backplane reset to obtain an inventory. Next: qualify the
FPGA-side backplane-I2C path and board-safe PCS diagnostic offline.
Evidence: [FTDI physical result](evidence/ftdi-sfp-initialization-2026-10-21.json).
Both local leases and SSH session were released; SFP enable state is retained.


FS media review2026-10-21: the manufacturer
[datasheet](https://img-en.fs.com/file/datasheet/sfp-gb-ge-t-1000base.pdf)
states that TX_DISABLE high/open disables its PHY and low enables it.
Therefore retained low TX_DISABLE is a necessary startup action; absence of
I210 carrier after it does not establish whether clock, host PCS or module
configuration is responsible. The family datasheet does not establish the
exact installed serial-number variant host mode; do not equate SGMII with
1000BASE-X or program undocumented PHY registers.


### Physical EKF preflight — 2026-10-21

Both local shared leases and remote Kasli lease held. Exact USB1-1 FTDI
channel0 at1MHz: OpenOCD0.12.0 IDCODE0x13636093 matches XC7A200T.
Only TAP initialization/IDCODE scan; no JPROGRAM/JSHUTDOWN, FPGA load,
board reset or persistent writes. DNA/current runtime remain unknown.
Three I210 now report1Gb/s full duplex with autoneg: enp21s0,enp23s0,enp25s0.
This proves copper-PHY carrier only, not host PCS or FPGA switching. Exact
panel-to-NIC permutation remains unverified. Management/Booster untouched.
SSH/remote/local leases released. Evidence: ekf-kasli-preflight-2026-10-21.json.
PanelV3 bitgen9365 completed with0warnings/0errors; qualification.json records
SHA/size and routed result. Image remains offline, not programmed.
Next safe work: determine existing FPGA runtime/restoration identity through
read-only configuration status/passive UART, then bounded diagnostic load
using confirmed board identity and same locks. Do not infer host PCS from
RJ45carrier or overwrite unknown runtime without restoration consideration.


### Three physical PCS links PASS — 2026-10-21

User explicitly authorized FPGA programming. Shared local EKF+board and remote
board leases covered exactUSB1-1 validation, SRAM load and12s UART capture.
OpenOCD0.12.0 returned0, IDCODE0x13636093. Image panel3-diagnostic-v3 SHA
1e0fb838d1be364881a2c8daae3a3075cf859fae2c3d140d897602a113563dbf.
UART interface2 at115200 yielded72bytes/12consecutive packets(seq11..22),
all checksums valid and all link masks7: SFP0,SFP1,SFP2 BASE-X PCS all UP.
I210 enp21s0/23s0/25s0 all retain carrier. This finite test establishes PCS
link admission with installed FS SFP-GE-T, not forwarding/BER/throughput or
long-duration stability. Diagnostic drains RX and emits only idle/AN symbols.
No Flash/OTP/Si configuration or channel-output writes. Diagnostic retained
in SRAM; prior unknown runtime replaced under explicit permission. All leases
andSSH released. Evidence: [physical capture](evidence/panel3-physical-2026-10-21.json).
Next safe work: add RX frame/error counters and finite packet generator/
checker, simulate, implement and validate directed frames before full switching
throughput. Link-loss/recovery and forced-mode tests also remain pending.

### SFP startup reinitialization confirmed — 2026-10-23

Under all EKF/Kasli leases,initial runtime silent;known-golden SRAM configuration
restored valid KD02 UART while PCS remained0. Read PCA9539 outputs/directions
0x74/75 allFF. Existing approved masked TX_DISABLE initialization (SFP0..2 low,
SFP3 high,output directions bit1 only) restored golden mask7. Then new cyclic-FDB
candidate passed finite smoke/burst.0x76 service and every other writable bit
preserved;no Si clock/reset/power/EEPROM/flash changes. Thus volatile expander
startup state matters:current panel image requires host FTDI initialization
after this reset/power state. Cold standalone SFP startup still needs the audited
FPGA-side I2C executor/sequencer;do not label this hardware result cold-boot PASS.
Evidence panel3-wrap-smoke-v1-2026-10-23/attempt5-results/sfp-init.json.

2026-10-23 runtime update: under both local EKF/DIOT leases plus remoteUSB1-1lease,
JTAG13636093 and dedicatedI210MACs verified; qualifiedKD03 diagnostic loaded to
SRAM only and retained, SHA35bba31e8ba581de7378dee18e141bb9ccf0bdfa92c5c74785a5bd27b27f1389.
Previous468e887c...789c6ce fallback staged/hashed. No SFP-init,Si,clock,flash,OTP,
NIC/RSS/NM configuration changes. UART count8/conservation and24 finite frames
PASS. Subsequent10sload observed14data-onlyFIFOrejects;physical datapath not yet
lossless. Allleasesreleased,finalXDP0/PCS7. Requires KD03decoder/version3explicit;
legacyKD02default retained in general tools. This does not prove cold standalone,
DIOTslot PHYs,full11+CPU or quadSoC integration. Evidence indexed in TEST_RESULTS.
