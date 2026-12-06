# Non-quiescing traffic candidate

Offline only; no live controller option or physical qualification yet.
The existing strict FPGA conservation test and historical FAILs remain unchanged.

The new offline review validates raw sequence records against the exact expected
count, native zero-copy, zero RX errors, final attached-pool ACK, valid link/counter
telemetry and clean NIC deltas. A caller must supply an independently established
source FPGA bank; choosing whichever bank happens to have enough frames is forbidden.
Source ingress must be at least the generated count. Receiver packets must equal
unique test frames plus explicitly classified foreign frames. Malformed or wrong
source test frames, duplicates, reordering and missing frames still fail.

Aggregate FPGA ingress exceeding test count is reported as unattributed, not
proven background. Other banks are also unattributed. Receiver foreign counts and
FPGA excess have different coverage and are not equated or subtracted to manufacture
exact conservation. The result proves test-sequence/header reception with observed
counter health; it does not prove byte-exact payload, all background delivery,
exact total ingress, configuration restoration, sustained traffic or wire rate.

Tests derive modeled variants from a retained passing physical RX record. Added
foreign/background/error fields are synthetic; no new hardware evidence is claimed.
Three new groups cover separate scope/strict rejection, foreign accounting, and
eight failure cases; four original strict-check groups pass.

Before live integration: verify generator result count/errors independently,
identity-to-FPGA-bank mapping, NIC/XDP/pktgen cleanup and unchanged static NIC policy
without writing NetworkManager. Preserve both pre/post inventories and report
asynchronous NM address/activation changes separately. Do not claim exact runtime
restoration when those change. Keep bounded profiles, readiness and shared leases.
Audit classifier treatment of short foreign frames and current fixed traffic
signature before any broad background tolerance; neither is silently waived here.


## Executor integration (offline)

Explicit `--background-review --stable-snapshots --source-fpga-bank N` selects
PASS_BACKGROUND_RX_TRIAL, distinct from the legacy PASS_SEQUENCE_TRIAL. Stable
pool snapshots are mandatory. Generator tuple/count/size and zero reported errors
are verified independently from receive success. Common cleanup still requires
empty XDP, ready PCS and absent pktgen. No NetworkManager calls were added.

Five executor test groups pass, including background success and nine failure
cases (sequence/overflow/generator count/timeout/XDP/PCS/receiver/readiness/cancel).
Three pure record-review groups also pass. Tests use mocked tools/processes.
The source-bank argument is a claim requiring independent mapping evidence;
it is not itself proof of mapping and must not be selected from the measured count.

C classifier now bounds each header read: short frames distinguishable as ARP,
IPv6 or TCP are foreign, without claiming their validity. Every truncated matching
prefix remains malformed. Existing sequence tests and short-frame controls pass
under GCC ASan/UBSan. The modified native probe has NOT been rebuilt/deployed or
hardware-tested; the currently installed binary remains unchanged. Before hardware,
build/pin the new probe, validate source-bank mapping from retained independent
records and add read-only before/after static-policy evidence. No higher-rate test
is qualified by these offline changes.


## Probe build, bank provenance and static-policy capture

Native probe built with GCC/O2/Wall/Wextra/Werror against private existing libxdp/
libbpf/libelf sysroot; device-free self-test PASS. Binary/source/compiler hashes
in evidence/afxdp-background-probe-build.json. Binary not deployed.

Three retained strict10k trials explicitly generated enp23→enp21 and observed only
bank2 ingress10000, independently of a future background trial. Mapping provenance
is evidence/afxdp-source-bank-evidence.json; confirm current cable identity under
leases before reuse, rather than inferring a bank from the new measured counts.

Background executor now captures read-only full inventory, NM policy and related
profile file hashes before/after. Static identity/PCI/MAC/master/XDP, sysfs, IPv6
controls, qdisc/filters, managed/autoconnect policy and profile hashes must match.
Dynamic addresses/routes/active-state changes remain explicit in a separate report;
this scope does not assert exact runtime restoration. Legacy strict comparator is
unchanged and still rejects the retained max50k dynamic-state change.

Five executor groups (including ten background failures), two static-review groups
and seven static negative variants pass. Read-only acquisition callbacks are wired
but not yet physically exercised; full inventory failure controls remain before
first background hardware sanity trial. No hardware access in this update.


## First physical sanity result

PASS1000/1000testframes at requested1000pps,60bytes, enp23→21; foreignRX4,
FPGAingress15/7/1007, zero new FPGA/NIC errors. Static policy/profile bytes PASS;
dynamic NM activation/IPv6 changes retained explicitly. XDP/pktgen cleanup and
PCS checks PASS, leases released. No NM/FPGA/config writes. Native probe deployed
and raw evidence independently replayed; not sustained or wire-rate qualification.
See evidence/afxdp-background-rx-v1-hardware-2026-10-22/summary.json.


## Three-size10k physical result

All30000testsequences across60/512/1514bytes pass at requested10000pps,10000per
trial. Queue2foreignRX0 each; FPGA17/0/10000,2/0/10000,2/0/10000. Zero newerrors,
static/profileintegrity andcleanupPASS. Aggregate excess remains unattributed.
NoNMwrites;leasesreleased. Independentrawreplay/sourcehashesPASS. Evidence
in evidence/afxdp-background-10k-hardware-2026-10-22/summary.json. Nextthree50k
profiles; finite one-way scope only, no priorFAILreinterpretation.


## Three-size50k physical result

PASS150000/150000unique across60/512/1514bytes,50000frames/request50000pps each.
Queue2foreign4/0/0; FPGA17/6/50003,1/0/50000,2/0/50000;zero newFPGA/NICerrors.
Static/profilechecks andcleanupPASS,leasesreleased. NoNM/FPGAwrites. Independent
raw/source/binaryhashreviewPASS. Excessunattributed,notexacttotalconservation;
finiteone-way only. Evidence/afxdp-background-50k-hardware-2026-10-22/summary.json.
Nextoffline80kprofiles/controls beforeHW;previousquiesced50kFAILunchanged.


## Three-size80k physical result

PASS240000/240000unique,80000frames/request80000pps each size60/512/1514.
ForeignRX4/8/0;FPGA11/6/80006,5/14/80013,1/11/80015. NewFPGA/NICerrors0,
static/profile/cleanupPASS;leasesreleased,noNM/FPGAwrites. Largeframe pktgen
interval1000083us gives79993.36pps,estimated984.238Mb/s with wireoverhead;
notcalibratedwiremeasurement. Finiteone-wayonly;nextcoordinatedlonger/concurrent
scope offline. Evidence/afxdp-background-80k-hardware-2026-10-22/summary.json.
