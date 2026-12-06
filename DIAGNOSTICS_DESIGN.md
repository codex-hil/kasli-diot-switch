# Wide diagnostics: staged implementation

Status2026-10-20: source-local counter primitive tested; **not integrated**.
The qualified switch remains RXER-v1, commit72e5447. This prototype does not
change its generated HDL, register map or measured resource/timing claims.

## Counting contract

New diagnostics will preserve existing devices0..3. Device4 is proposed, not
implemented; software must not access it yet. Counters are unsigned64-bit,
modulo2^64, cumulative between global resets. Administrative disable and link
loss must not clear lifetime totals. Local reset release must be synchronized
before enabling counts; asynchronous assertion must work with a stopped clock.

Count events at their source, then transfer held snapshots with a handshake.
Do not transfer per-frame pulses or event toggles across clocks to accumulate
lifetime totals: existing diagnostic synchronizers are unsuitable for arbitrary
bursts. Snapshot coherence within a source bank does not imply an atomic view
of all ports. A future CSR contract needs explicit request/completion generation
and source availability; a stopped clock must produce stale/not-ready status,
not a false fresh zero. Publish both halves of every64-bit value from the same
completed snapshot, and keep it stable across software reads.

Ingress rejected frames and egress rejected copies are separate quantities.
Multiple integrity causes on one frame increment ingress-drop once. CRC and
PHY cause counters may both increment, but neither is itself a total-drop count.
RX/TX byte counters require qualified byte-count increments, not this primitive's
one-bit event input. Define FCS inclusion consistently for physical and CPU ports
before exposing byte registers. Physical link transitions must be taken before
administrative masking, with reset establishing a baseline rather than an edge.

## Verified source locations and hazards

- Adapted `switch_port_rx` checks frames in `rx_clk`; use frame-final decisions
  before their `sync_pulse2pulse` conversion. Bad FCS classification is available
  from `chk_result.reason`; PHY-abort capture must be aligned to the frame,
  including the matched checker/CRC latency. Do not count raw RX_ER levels.
- `fifo_packet.vhd` lines420 onward generate `wr_ovrflow` once at a rejected
  commit, rather than once per blocked byte. `in_overflow` exposes this in the
  input domain; `out_overflow` is a synchronized diagnostic. An explicit revert
  (bad frame) does not also generate this commit-overflow event. Count final
  rejection and reason with their actual pipeline latency, not by OR-ing
  unrelated pulses from different stages.
- `switch_core.p_err_sw` OR-reduces per-port overflow pulses for global diagnostic
  toggles. This loses simultaneous-port multiplicity; it cannot supply a global
  packet-drop counter. Per-port source counters are required.
- `mac_core.u_lookup.read_found` is the management table-scan response, not a
  packet lookup hit. `mac_lookup` uses `find_dst_ok` / shared-TCAM completion for
  actual destination searches depending on cache policy. Instrument a qualified
  unicast destination completion once per packet, retain source-port identity,
  and exclude broadcast/multicast/control-policy forwarding. `out_valid` is a
  held result until `out_ready`; counting every valid cycle would overcount.
- FLOOD_ONLY has no FDB queries: report counters zero with capability absent,
  rather than treating every flooded frame as an FDB miss.

## Completed primitive validation

`prototypes/diagnostics/event_counters.vhd` supports independent one-event-per-
cycle counters and captures including events on the capture edge. Capture does
not clear totals. It deliberately contains neither CDC nor a CSR implementation.
It requires a locally safe reset release from its eventual caller.

Run `python3 scripts/test_event_counters.py`. Private GHDL4.1.0 LLVM work library
is isolated from the full-switch simulation library. Test completion at10286ns:
1025 consecutive simultaneous events, a held snapshot while totals advance,
independent channel counts, repeated capture, modulo rollover using an8-bit
instance of identical RTL, asynchronous snapshot/total reset and recovery.
No64-bit rollover simulation or hardware validation is claimed. Log:
[evidence/diagnostics-event-counters.log](evidence/diagnostics-event-counters.log).

Next: integrate source-bank events and explicit snapshot freshness, test real
CRC+PHY co-occurrence/drop conservation, congestion and FDB transaction counting,
then remeasure both complete11-physical+CPU modes with Vivado synthesis, route,
resource budgets and strict CDC review. Existing RXER-v1 measurements cannot
qualify that future integrated version.

## Explicit freshness mailbox prototype

`prototypes/diagnostics/diagnostic_snapshot.vhd` adds a separate source/destination
handshake with one outstanding request. The destination accepts a one-cycle
request only when `busy=0`; requests while busy are ignored, not queued. On
acceptance, `valid` clears while the previous payload stays readable. On
completion, `data` is replaced atomically, `valid` sets, `completed` pulses once,
and the32-bit generation increments modulo2^32. Generation is not persistent
across global reset. A caller must not hold request high through completion,
because that constitutes another request when the mailbox becomes idle.

The source samples `src_data` into a held register after synchronizing the
request. The acknowledgement crosses two destination flops before publication.
No subsequent source overwrite is allowed until another accepted request reaches
it. Independent local two-flop reset-release chains share asynchronous global
reset assertion, including with a stopped source clock. There is no autonomous
timeout: software may observe busy indefinitely when the source is stopped.
It must not clear busy/reuse a handshake epoch through a destination-only reset.
Only a shared reset cancels the outstanding transaction in this prototype.

Source data must already be synchronous to `src_clk`. This does not itself
connect to the event bank, qualify ingress/egress decisions or implement device4.
In particular, connecting its input to an old counter snapshot without arranging
capture first would incorrectly publish stale totals. Integration must provide
live source totals or an explicit capture-before-ack sequence.

GHDL regression `scripts/test_event_counters.py` now additionally tests20
successive fresh snapshots of a changing64-bit complementary payload, held data,
exact generation increments,40 destination cycles with a stopped source and
busy requests, single completion after restart, and reset cancellation while
the source is stopped followed by clean recovery. Completion3306ns; log
`evidence/diagnostics-snapshot.log`. This digital simulation is not metastability
or physical skew proof. The prototype is outside the qualified switch source
set: no resource, timing or CDC implementation result is claimed for it. Before
integration, add specific held-payload timing constraints and endpoint review;
ASYNC_REG annotations alone do not qualify a multi-bit transfer.

## Connected lifetime bank and mailbox

`diagnostic_event_bank.vhd` now connects the counter bank's **live source-domain
registered totals** directly to the held-payload mailbox. The optional local
capture output is unused. This avoids acknowledging a stale intermediate
snapshot. A two-flop asynchronous-assert/synchronous-release source reset feeds
the event counters; port enable and link state are deliberately absent from the
reset interface. Events must already be qualified source-domain strobes.

The mailbox capture edge observes counter totals from the preceding source
edge, following VHDL synchronous register semantics. Events at that capture edge
remain in lifetime totals and appear in later snapshots. All channels share the
same capture boundary. Software cannot infer that boundary's wall-clock time
from the completion edge; future timestamping would require a separate field.
The destination counter bank remains held until the next completion or reset.

The combined regression uses independent10ns/14ns clocks and an independent
source-domain event-count scoreboard. After more than255 events,20 successive
requests must return strictly advancing equal counts on two concurrent channels
and zero on an inactive channel. Following event quiescence, the entire bank
must exactly equal the scoreboard. It also checks held published data, persistence
across stopped source clocks and clearing on global reset. Completion8226ns;
exact event count appears in `evidence/diagnostics-event-bank.log`. All earlier
primitive/mailbox tests rerun in the same command and isolated work library.

This is integration **within the diagnostic prototype**, not into `switch_system`.
No new ConfigBus device is exposed. Next steps remain source event taps and a
CSR request/completion API, including software polling and split64-bit reads.
No new synthesis, routed timing or full-subsystem qualification is claimed.

## ConfigBus frontend prototype

`diagnostic_cfgbus.vhd` implements a destination-clock frontend for one bank of
COUNT64-bit counters. Default device4 remains **unconnected in switch_system**;
existing devices0..3 are unchanged. The implemented prototype register map uses
32-bit word offsets within its device:

| Offset | Read | Write |
|---|---|---|
|0|bit0 busy,bit1 valid,bit2 rejected-request sticky|bit0 request;bit2 clear rejection (W1C)|
|1|Completed generation|Ignored|
|2|Counter count|Ignored|
|3|ABI version0x00010000|Ignored|
|4+2*n|Counter n low32 bits|Ignored|
|5+2*n|Counter n high32 bits|Ignored|

Control writes require byte lane0. A request while busy is discarded and sets
rejected; rejection wins if the same write also clears it. Software must poll
busy=0, issue one request, then wait for valid=1,busy=0 with a changed generation
before consuming the result. Reads are side-effect free. Under a single-manager
contract, issue no new snapshot until both halves/all required counters have
been read. Multiple independent managers require external serialization or a
read-generation-before/after retry loop; these registers do not freeze a bank
on the first low-word read. Global reset invalidates any in-flight read protocol.
There is no request queue and no timeout pretending a stopped source is ready.

Unmapped reads on this device return ConfigBus rderr; other device addresses
produce no response. Reserved/read-only writes are ignored, matching the existing
Wishbone adapter's posted-write behavior. ConfigBus reset suppresses commands
and clears the rejection flag; integration must drive the bank and frontend from
the same global reset rather than resetting only one handshake endpoint.

GHDL CSR frontend test PASS at566ns, including explicit values with nonzero
high32 bits, all channel/half offsets, status/generation/version/count reads,
byte-lane masks, ignored read-only writes, request qualification, busy rejection,
W1C precedence, out-of-range reads, device isolation and reset. The runner now
analyzes pinned upstream common_functions/common_primitives/cfgbus_common into
its isolated work library. All four diagnostic test groups pass in
`evidence/diagnostics-cfgbus.log`. This frontend test uses supplied bank data;
the bank/mailbox have their separate connected regression. End-to-end ConfigBus
through the actual event bank, then existing Wishbone bridge, is still required
before attaching real switch events. No full subsystem measurement changed.

## End-to-end existing Wishbone bridge regression

`diagnostic_wishbone_tb.vhd` connects the unchanged production
`rtl/register_interface.vhd` to the prototype ConfigBus frontend, actual mailbox
and actual64-bit lifetime counters. It drives Wishbone Classic transactions at
10ns, independent source events at14ns, and uses device4 word addresses4096..4103
(byte offsets0x4000..0x401c). No mocked snapshot data or completion is used.

Five diagnostic groups now pass with `python3 scripts/test_event_counters.py`.
The new end-to-end case completes at7486ns and independently conserves399 events
per active channel. It checks polling, generation, stable low/high reads while
new source events continue, equal channel snapshots, exact totals after event
quiescence, busy/rejected/W1C through real bus writes, stopped-source stale data,
single completion after restart, unmapped-register error, absent-device timeout,
read recovery after both bus errors and global reset of a pending snapshot.
The retained CSR-only fixture supplies nonzero high32-bit values; the connected
lifetime test does not claim to simulate2^32 real events. Log:
`evidence/diagnostics-wishbone.log` contains all five regression completions.

The tested bridge is not changed. The diagnostics remain under `prototypes/`:
no new device is wired into the actual switch top, no packet-derived events
are counted yet, and no physical implementation acceptance is claimed. The next
integration must choose precisely aligned source events and preserve the same
global reset contract, then qualify the changed whole subsystem.

## Real packet-FIFO source-event conservation

`diagnostic_fifo_tb.vhd` instantiates the actual `fifo_packet` from the prepared
adapted fast simulation library, with1KiB byte storage,two packet descriptors,
8ns input and14ns output clocks. Counters observe native input-domain
`in_overflow` and explicit `in_write AND in_last_revert`, not synchronized
core diagnostic pulses. Output is stalled while six valid64-byte packet commits
and two explicit frame reverts are offered, then drained and checked byte by
byte and by packet boundary.

`python3 scripts/test_diagnostic_fifo.py` passes at7665ns:8 offered =2 exact
output packets +4 overflow rejects +2 explicit reverts. Explicit reverts while
the descriptor queue is full do not also increment the overflow count. Multiple
blocked bytes do not count as multiple overflow frames. Draining does not alter
ingress-drop counts. The test requires the current fast library prepared by the
normal switch simulation flow; elaboration treats missing bindings as errors.
It does not reanalyze or change any existing adapted switch entity. Log:
`evidence/diagnostics-fifo.log`.

This proves the tested native FIFO event contract, not packet-checker alignment
or all switch drop causes. In particular do not OR source decisions from
different pipeline stages to form one drop pulse: an overflow for frame A can
coincide with a checker rejection for frame B. Keep exclusive counters and sum
snapshot totals, or align final decisions by frame before counting. Full RX
checker/FIFO instrumentation, PHY+CRC co-occurrence and FDB taps remain pending.

## Real checker decision counters

`python3 scripts/test_diagnostic_checker.py` adds64-bit counters to the existing
byte-scored frame-abort fixture without changing the checker or switch sources.
It derives an ignored build fixture from `sim/frame_abort_tb.vhd` and elaborates
against the prepared current fast library, with missing bindings fatal.
Native same-clock events are `out_write AND out_result.commit`,
`out_write AND out_result.revert`, and qualified rejection reasons BADFCS/BADFRM.
Intermediate held reason values are not counted without the final revert strobe.

All six widths1,2,4,8,16,64 pass:12 complete decisions =6 accepts +6 rejects,
with1 BADFCS and5 BADFRM. Original per-frame byte, length, reason, reset, partial
final-word and back-to-back checks remain active. Frame6 deliberately has both
PHY abort and invalid FCS; it counts once in total rejects and once in BADFCS.
The test includes good recovery frames so idle errors and reset history cannot
inflate the counters. W64 is a checker unit configuration, not a physical-port
claim. Log `evidence/diagnostics-checker.log` retains all six completions.

Important limitation: BADFRM is a broad final reason (length/source/PHY), not an
independent PHY-error flag. BADFCS has priority, so a PHY+CRC frame does not appear
in BADFRM. A production PHY-frame counter needs an independently aligned abort
flag from the CRC pipeline alongside the final decision. These tests prove
exclusive final disposition/counting and CRC classification, not completeness
of the required separate PHY diagnostic. No raw RX_ER pulse CDC or inferred
PHY count from BADFRM is introduced. The actual switch top remains unchanged.

## Independent native PHY/CRC causes implemented

The adapted checker generator now exposes optional `diag_valid`, `diag_phy`,
`diag_crc` outputs. These are synchronous to its input/checker clock at the
native CRC decision boundary, **before** the output register or FCS stripping.
Count causes only when diag_valid is high; the flags themselves are held levels.
A complete frame produces one decision. diag_valid is suppressed during reset;
an unfinished frame discarded by reset does not invent an EOF event. The causes
are independent: both can be true for the same frame. No packet data or final
commit/revert decision has been changed. Existing users can leave outputs open.

The diagnostic checker regression now counts seven native/final events:
6accepted,6rejected,1BADFCS,5BADFRM,6independent PHY,1independent CRC and12native
EOF decisions across the same12 frames. All six widths pass, including combined
PHY+CRC and back-to-back frames. The earlier frame-abort regression also passes
all six widths with its unchanged entity maps. Full fast-library switch-directed
compile/elaboration completed successfully after adapter regeneration.
Logs:diagnostics-phy-independent.log,diagnostics-phy-abort-regression.log and
 diagnostics-phy-compile.log; source hashes:diagnostics-phy-inputs.json.

An intermediate test invocation overlapped the shared fast-library rebuild and
failed because a dependency was temporarily unanalyzed. No result from that
invocation is retained as PASS; final tests ran sequentially after rebuild.
The diagnostic runner now follows the existing checker test convention and
uses the prepared library without reanalyzing the checker, avoiding dependent
architecture invalidation. Do not run against a stale prepared library.

These new checker outputs are not yet wired through switch_port_rx/core into
per-port counters. Changed source is not qualified by old RXER-v1 route reports;
README and acceptance status explicitly mark full implementation pending.

## RX port/core source-event export

The adapter generator now exports `switch_port_rx.diag_events(4:0)` and flat
`switch_core.rx_diag_events(5*PORT_COUNT-1:0)`. Slice5*n+4:5*n belongs to regular
port n and is synchronous to that port's `ports_rx_data(n).clk`, **not core_clk**.
Extended portx ports are not included. Optional outputs default open for existing
users. The current subsystem's physical+CPU ports all use the regular port path.

Bit0 is native checker EOF;bit1 qualified independent PHY;bit2 qualified CRC;
bit3 final post-VLAN/PTP explicit revert;bit4 native FIFO overflow. All are
suppressed by the local RX reset. Causes and final outcomes are intentionally
separate stages. Do not OR bits1..4 into a drop event: causes overlap and stage
latencies can overlap adjacent frames. In the current non-precommit ingress,
final explicit reverts and commit-overflow rejects are exclusive per frame;
their cumulative totals can be summed for completed ingress rejects. Reset-
interrupted frames still require separate treatment in a full lifetime API.

Full fast switch-directed elaboration PASS after regeneration. The new
`test_diagnostic_rx_path.py` drives the existing scored-fixture stimuli through
actual switch_port_rx (checker+2KiB/16-descriptor FIFO), with logging/PTP/VLAN
and pause disabled. Widths1,4,16 pass:12 checker EOF,6PHY,1CRC,6final reverts,
0overflow,6output packet boundaries. The pre-existing checker test scores bytes;
this RX-path test counts output boundaries and source events, and does not claim
independent output-byte scoring. Source/core clocks are the same in this focused
RX test; independent-clock FIFO and mailbox tests remain separate regressions.
Log:diagnostics-rx-path.log. Native byte port width1 is included. No banks/CSR are
yet connected in switch_system. New whole-subsystem route/CDC reports remain
required before the changed version can use any implementation PASS label.

## switch_system integration (development, qualification pending)

The four synthesizable diagnostic modules moved from prototypes/diagnostics to
rtl/. Tests were updated to use their new paths. `switch_system` now instantiates
five64-bit lifetime counters and a coherent mailbox for each physical RX port
and logical CPU RX port, with source clock ri(n).clk and **global rst** for the
lifetime bank. Link/admin resets gate source events in the RX path but do not
clear already accumulated bank totals. Per-port snapshot resets remain global.

ConfigBus device4 is now connected. Port n occupies word registers16*n..16*n+15:
status/generation/count/version at+0..3 and five low/high pairs at+4..13.
Offsets+14..15 return error. CPU port index is P. Word Wishbone base is4096+16*n;
byte base is0x4000+64*n. Each slave responds only within its16-word window, so
OR-merged replies cannot mix adjacent banks. The frontend now supports BASE_ADDR
and WINDOW_WORDS; the unit test additionally covers two real adjacent slaves,
nonzero base register reads and no control-request leakage between banks.

Five-bit event order remains EOF/PHY/CRC/final-revert/native-overflow. Device4
covers these RX counters only: it does not yet provide all required TX/byte/link/
FDB counters. Core existing devices0..3 and external Wishbone/CPU ports are
unchanged. Banks cannot produce a globally atomic all-port snapshot.

All five isolated primitive/CSR/Wishbone groups pass after relocation;
evidence/diagnostics-integrated-primitives.log. Full regenerated fast
switch-directed compile/elaboration passes in diagnostics-system-compile.log.
A new two-physical+CPU traffic regression was started with W4; its status must
be read from diagnostics-system-directed-2.log before claiming functional PASS.
No new Vivado synthesis/route/CDC results exist for the integrated version yet.
Historical prototype sections above describe earlier checkpoints, not current
module locations or device4 connectivity.

## Actual switch-system Wishbone acceptance fixture

`make_diagnostic_system_test.py` derives a focused test from the existing
byte-scored switch-directed fixture. `compile_diagnostic_system.py` compiles it
against the prepared fast library and atomically publishes the executable.
Run with `GHDL_TEST_TOP=switch_diagnostic_system_tb GHDL_DATA_BYTES=4 python3
scripts/run_directed_cached.py 2`. Compile the current full switch library first;
the runner does not certify that a cached library matches current source.

The focused traffic covers unknown/learned unicast,multicast,broadcast,bad FCS,
maximum-size frames and CPU injection, retaining the original egress byte/FCS
and CPU-data scoreboards. It then reads actual device4 through the existing
Wishbone bridge. Expected physical-port0 totals:6EOF,0PHY,1CRC,1revert,0overflow;
port1:1EOF and no errors;CPU:1EOF and no errors. It polls busy/valid, verifies a
single generation increment,checks all low/high words and bank counter count,
and repeats port0 reads after administrative disable/re-enable to prove lifetime
retention. This fixture contains no intentional raw RX_ER assertion; combined
PHY/CRC is covered by the separate real checker/RX-path tests.

At the time this fixture was added, the earlier full integrated2-port+CPU
learning traffic regression passed at159493ns (diagnostics-system-directed-2.log).
The new counter fixture result is recorded separately and must not be inferred
from that earlier traffic-only PASS. New route/CDC and11-port functional results
remain pending for the integrated lifetime diagnostics.

Initial actual-switch counter fixture result: **FAIL at86469ns**, snapshot
status/timeout on the first bank read (diagnostics-system-counters-2-before.log).
The earlier primitive/bridge tests and traffic-only switch PASS do not qualify
this failing integrated path. A debug rerun now includes bank index and numeric
status in the assertion; diagnosis/fix and positive rerun remain required.

## Accepted-request rejection bug: reproduced and corrected

The debug switch failure returned status6 (valid=1,rejected=1,busy=0), rather
than an actually stalled mailbox. The request had completed, but the frontend
had also incorrectly set its sticky rejected flag. Adding a strict no-rejection
assertion to the fast connected Wishbone test reproduced this at5246ns.

The frontend runs on cfg_cmd.clk, which is forwarded through the bridge record.
The mailbox destination originally used raw system clk. Though intended to be
the same physical clock, these have different VHDL delta scheduling: the mailbox
could update busy before the frontend evaluated that same accepted command.
The integration now connects mailbox dst_clk to cmd.clk, exactly the frontend's
management clock. The connected Wishbone test uses the same arrangement. This
makes the synchronous acceptance/rejection contract explicit; it adds no clock
frequency, asynchronous domain or intentional hardware delay. It is not a new
false path or a waiver of a status error.

Before-fix connected regression fails with "accepted request falsely rejected"
(evidence/diagnostics-clock-before.log). After-fix all five diagnostic groups
pass, with exact399-event conservation and no false rejection while retaining
deliberate busy-rejection tests (diagnostics-clock-after.log). Whole-switch
counter-read acceptance is being rebuilt/rerun and must separately PASS.

Corrected whole-switch counter acceptance now **PASS at90021ns**:
`diagnostics-system-counters-2-fixed.log`. All physical0/1 and CPU2 banks have
exact expected counts through Wishbone, generation advances once/request, and
physical0 cumulative counts persist after administrative disable/re-enable.
No source-counter expectations or integrity assertions were relaxed to pass.
Updated current test source hashes:diagnostics-system-fixed-inputs.json.

New complete11-physical+CPU learning subsystem synthesis was started in
Vivado2025.2 for xc7a200tffg1156-3, label11-rxdiag-v1-learning-real, generated
input11-rxdiag-v1-learning. It includes real LiteEth PCS/GTP and integrated RX
banks. The frozen source manifest/snapshot is under its evidence directory.
At this checkpoint it is RUNNING, not a measured resource PASS. Route,CDC,full
11-port functional/congestion regression and the FLOOD_ONLY remeasurement are
still required. No board bitstream or physical-device action is authorized by
these internal implementation fixtures.

## Next FDB source-event boundary (review, not implemented)

Pinned `mac_lookup` already has destination completion `find_dst_rdy`,found
`find_dst_ok`,source-port `find_psrc`,special-address `find_dst_all` and filtered-
control `find_dst_drp`. A future hit/miss tap should qualify a destination
completion excluding special/filtered destinations. Shared-TCAM mode alternates
DST/SRC with `tcam_tog`,so never count raw tcam_ok every cycle. Dual-TCAM mode
must use its separately aligned destination completion too. `read_found` remains
a management scan result and is unsuitable. `mac_core.gen_learning` is the only
FDB instantiation; gen_flood must expose capability-absent/zero query counters.
Exports must retain source-port metadata,be counted in core_clk,then published
with a clearly documented management window. Timed aging remains separate from
these accounting taps; the existing scrub request is not elapsed-time aging.

The reviewed native FDB tap has now been exercised in a **renamed isolated copy**
of pinned mac_lookup,generated under ignored build/diagnostics by
`test_fdb_events.py`. No production adapter/entity/source manifest changes.
Qualifier is find_dst_rdy AND NOT find_dst_all AND NOT find_dst_drp,with
find_dst_ok selecting hit/miss,and aligned find_psrc metadata. W1/4/16/64 pass
learning A,known unicast to A,unknown unicasts,broadcast,multicast,filtered control
and held result. Exactly1hit+2misses are counted; special3queries are excluded.
This validates a candidate tap without touching the qualified RXDIAG-v1 fabric.
Next integration must regenerate a real mac_lookup adapter,exclude its upstream
duplicate from source lists,propagate strobes/port identity through mac_core and
switch_core,and expose a core-clock bank with FLOOD_ONLY capability absent.
Test actual configured replacement policy and back-to-back queries before full
subsystem remeasurement. Reset/aging interactions remain separate tests.

## FDB development integration (unqualified implementation)

`make_fdb_adapters.py` now recreates mac_lookup and extends recreated mac_core
and switch_core with optional hit/miss/source-port outputs. Upstream mac_lookup
is excluded from full/system synthesis and simulation lists to avoid duplicate
entities. gen_flood explicitly drives zero hit/miss and port0; it has no FDB.

`switch_system` connects core-clock events to two64-bit counters per physical/
CPU source port. Device5 uses8word windows per port:status,generation,count,
version,+4/+5 hit low/high,+6/+7 miss low/high. Wishbone byte base0x5000+32*n,
word base5120+8*n. Device4 RX bank map remains unchanged. The frontend's new
AVAILABLE generic defaults true for existing users; device5 sets it false in
FLOOD_ONLY,so count register returns0 (capability absent),while both data counters
remain zero. Snapshots are still well-defined even for absent-capability banks.

Actual production mac_lookup PLRU test PASS W1/4/16/64 using the prepared rebuilt
library (`test_fdb_events.py --production`),exact hit1/miss2/special3 exclusion,
source metadata and held-result nonduplication. The WRAP exploratory mode remains
available. Full switch elaboration and five primitive groups PASS after bank
integration. Actual switch test now checks per-source hit/miss totals and FLOOD
capability through Wishbone; its two-modeP2 runs are pending. No FDB aging or
saturated-query/reset interaction test is claimed yet. Changed subsystem needs
fresh synthesis/route/CDC; old RXDIAG-v1 is a frozen baseline,not this revision.

FDB-v1 actualP11W16 full RX+FDB/all-bank diagnostic tests now PASS in both modes
at94413ns; exact physical/CPU counts and absent flood FDB capability are checked
through Wishbone. Learning full-subsystem synthesis resource gate PASS:
34967LUT/47167FF/24BRAM/0DSP,11GTP/22BUFG/7PLL/6MMCM. Fresh synthesis CDC audit
and route are running; no routed FDB-v1 acceptance claim yet. Startup prototypes
are outside this subsystem source set and are not qualified by these reports.
