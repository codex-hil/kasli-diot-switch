# Dedicated NIC isolation candidate

Status: design and read-only collector only; no mutation implementation or hardware
admission. Previous sequence delivery PASS / overall conservation FAIL is retained.

The stable-pool trial delivered1000/1000 frames but recorded11extra bank0 frames.
The passive control physically observed outgoing IPv4 and IPv6 without a generator.
A private network namespace is a candidate to remove host service traffic while
retaining igb and native AF_XDP. This must be evaluated against actual EKF state.

## Read-only prerequisites

Run scripts/collect_ekf_isolation_preflight.py under all3shared leases. It collects
only enp21s0/enp23s0/enp25s0: link/address/route/qdisc/filter state, driver, exact
PCI device, flags/MTU/MAC, per-device NetworkManager connection identity and IPv6
settings. Unknown/missing state is not permission to infer a restore recipe.
The management enp0s31f6, enp22s0/enp24s0 and other hardware stay outside scope.
Do not stop system networking services or change persistent connection profiles.
No VFIO, IOMMU bypass or bridge/controller movement.

## Proposed lifecycle, pending inventory review

1. Hold EKF/localKasli/remoteKasli leases throughout inventory, isolation, test,
   restoration and fresh validation. Pin an open FD for the original network
   namespace, record identities, and require no prior XDP/pktgen or other owner.
2. Reject unexpected bridge/bond membership, addresses/routes, custom filters,
   queue configuration or unsupported service restoration. Do not silently flush
   unknown configuration. Namespace name must be unique and owned by this run.
3. If admissible, create one temporary namespace. Disable automatic IPv6 there
   before devices enter it. Move only the3verified test functions; run no DHCP,
   network manager, bridge, routing daemon or other unsolicited traffic source
   inside it. Preserve device MAC/MTU and explicit original service metadata.
4. Run existing bounded test processes in that namespace with the same inherited
   boardlease. Keep FPGA/UART capture and exact conservation gates. Take idle
   evidence first; unknown ingress traffic still rejects the test.
5. Stop and join only owned processes, remove only owned XDP/pktgen, and explicitly
   move each physical interface back to the pinned original namespace before
   deleting the temporary namespace. Never rely on deletion as restoration.
6. Restore reviewed per-device state/service attachment and verify actual identity,
   link/address/route/queue/filter configuration plus all3freshPCSready. Record
   deviations as restoration failure, retain evidence and do not start another run.

Every completed mutation needs a durable rollback journal before the next one.
Fault tests must cover failure after each move and during restoration, process
survival, name collision, lost identity and parent cancellation. No blanket
namespace deletion, broad process kill or global network service changes.
SIGKILL or host failure cannot be treated as automatically restored by a finally
block; the journal and pinned device identities are required for recovery.

## Current validation

Collector allowlist/read-only command controls and dry-run PASS offline. No
namespace/NIC/service changes occurred. Next: collect actual state under leases,
review whether this lifecycle can restore it, then implement and fault-test the
transaction before any physical move. This is not permission to relax frame counts.

The upstream iproute2 manual describes independent namespace networking and notes
that processes can retain a deleted namespace and its physical devices:
https://man7.org/linux/man-pages/man8/ip-netns.8.html


## Actual EKF read-only inventory — 2026-10-22

All3interfaces are NetworkManager managed with runtime autoconnectyes. enp21s0
is connecting with profile f9406ee0-ea4d-3982-9173-db7fdaf4faf8 (Wiredconnection3),
automaticIPv4/IPv6, and IPv6linklocal fe80::58d1:8f69:94dc:40d4/64. Other2have
no addresses, all3noIPv4routes/master/TCfilters. Queueconfiguration is mq with
4fq_codel leaves. Linkflags1003/MTU1500/MAC/PCIidentity/IPv6settings recorded.
No namespaceexists; requiredtoolsavailable. Allreadsunder3leases, released;
no mutation. [Raw state](evidence/ekf-isolation-preflight-2026-10-22/summary.json).

Automaticprofile activity is a plausible source of background; individual prior
frames remain unattributed. Before implementing namespace movement, assess the
smaller reversible alternative: per-device runtime manager/autoconnect quiesce
plus reviewed IPv6 settings, preserving all persistent profiles and qdiscs.
No globalservice changes. Restore original runtime flags/profile eligibility and
verify addresses/routes/queue/identity, recognizing that DHCP connecting is a
transient state rather than a fixed saved address. This alternative is not yet
implemented or hardware-admitted; exact command semantics and rollback controls
must be reviewed first. Existing namespace design remains an alternative.


## Runtime-only quiesce plan — 2026-10-22

Officialnmcli device-set managed without --permanent affects runtime; the planner
uses per-device autoconnectno/managedno, per-device disable_ipv6=1 and restores
original values. Persistent connection profiles and global networking stay outside
scope. Existing address removal/recreation is a known effect to verify, not an
implicit promise of lossless live connectivity on test ports. Plan contains12
reviewableoperations/undo and originalautomaticprofileidentity; executesnothing.

The observedoriginalstate is automaticconnecting, not DHCPsuccess. Restore must
verify originalruntimebooleans, preservedprofileidentity/policy and expected
link/address/route/qdisc conditions, with explicitdynamic-address status. Exact
NetworkManager internal override provenance is not exposed by this inventory;
restoration is functional runtimepolicy verification, not proof of daemon state
byteidentity. Unknown/changed inventory rejects mutation. Freshdevice readback,
intentjournal, ambiguous-timeout handling, reverseattempted rollback and full
failure-control tests are still required before a runner is admitted.
[Plan](evidence/ekf-runtime-quiesce-plan.json),
[officialsemantics](https://networkmanager.dev/docs/api/latest/nmcli.html).


## Journal engine offline controls — 2026-10-22

The callback engine reserves a unique journal, writes/fsyncs operationINTENT
before invoking a mutation, and records each attempted action even when its
result is ambiguous. Rollback reverses allattempts, continues afterundoerrors,
andrequires independentrestoreverification. Journalingfailureblocksnewmutations;
a laterjournalfailuredoesnotpreventbest-effortrollback. Successstatus is
PASS_CALLBACK_TRANSACTION_RESTORED only, not physicalNICqualification.

10testsPASS including24before/aftereffectfailureplacements across12operations,
failedrollbackcontinuation,cancellation,quiet/testfailure,existingjournal anddisk
errorsbefore/aftermutation. Tests use modelstate andrealtemporaryfilefsync, noNIC
callbacks. A real bounded hardwareexecutor/readback andfreshstateadmission are
still absent; do not treat this engine as an executablequiesce command.
[Evidence](evidence/ekf-quiesce-transaction-candidate.json).


## Bounded operation backend — 2026-10-22

QuiesceIO has an explicitliveconstructor withroot/remoteleaseguards; offline use
requires an injectedfakebackend. It canonicalizes only revieweddevicecommands,
checksPCI/MAC/name/master/XDP beforewrites/readback, boundscommands6s and never
uses a shell. Timeoutreadback is diagnostic: itdoesnotconvertambiguousfailureto
success. Thejournalmustundoallattempts.9offlinecontrolsPASS; nohardwarecommands
run. Thereisnoyetadmitted CLI composingfreshinventory, durablejournal, thisbackend,
independentrestorepolicycomparison and quiet/test/restorationcaptures.


## Independent observed-state verification — 2026-10-22

verify_ekf_restore.py compares actualsnapshot data independently of undo command
status. It rejects changedidentity, master/XDP, linkstate, IPv6settings, addresses/
routes, qdisc/filters andmanager/autoconnect/profileidentity/policy. Address
lifetimes may count down; addressidentity/scope/prefix/flags still match. Profile
comparison covers collectedfields, not allpersistentfilebytes ordaemoninternals.

Verified offline: identicalinventory+11badstate controls; fulljournal/IO/verifier
model success plus12timeoutsaftereffect. The model doesnotemulate NMtiming or
addressregeneration. Beforephysicaltest, runnerneeds freshsnapshotpolicyadmission,
quietFPGA/packetobserver gates, boundedcancellation, independentfinalcaptures and
persistentprofile-integrity evidence. Firstphysicalwindow shouldquiesce/restore
withouttraffic, thenadmit traffic onlyafterthatlifecyclepasses.


## Explicit quiesce-only runner — 2026-10-22

run_ekf_quiesce_only.py defaults to dryrun. Explicitexecute validatesroot/boardlease,
collectsfreshinventory/NMfields, plansonlyknownstate, hashesrelatedprofilefiles,
andcomposesjournaledboundedoperations. Itadmitsquietonlyifnoaddresses andfresh
FPGAtelemetrydoesnotadvanceframecounters. ItneverlaunchesgeneratororprogramsFPGA.

RestorationcollectsindependentPCS/inventory/profilehashesevenifonecheckfails;
allmustpass. Profilehashselection usesactiveUUID/interface/MAC andstoresonly
hashes; unsupported/missingrequiredprofiles rejectbeforemutation. PhysicalNM/
addressregenerationisstilluntested. Offlinefullcontrollermodel success+5fault/
cancellationpathsPASS; firstphysicalwindowisrestorequalificationonly,nottraffic.


## First physical lifecycle PASS — 2026-10-22

All12operationsandreverseundos executedunderall3leases; freshindependentrestore,
relatedprofilehashes andPCSallPASS. QuietnoIP/zeroFPGAingresswindowPASS.
Managementinterfaceunmodified, no generator/XDP/FPGAprogramming. Thisqualifies
thisboundedquiesce/restorelifecycleonly. NextfixedlowrateAFXDPtrialmustbeexplicitly
composedandfault-tested; earlierwholetrafficFAILresultsremainunchanged.
[Evidence](evidence/ekf-quiesce-only-hardware-2026-10-22/summary.json).


## Explicit traffic composition candidate — 2026-10-22

--traffic-probe FILE optsintofixed1000frame/1000pps/60byte enp23→21 AF_XDP trial
insidequiesce transaction. Defaultremainsnogenerator. Strictinnerconservation,
stableACKandindependentcleanupresults required; allattemptedquiescechangesundo
ontrafficpass/failure/timeout/cancel. OfflinefullcontrollermodelPASS. Composed
physicaltestremainsNOT_RUN; previousphysicalquiesce-onlyPASSdoesnotqualifytraffic.


## Three-size quiesced AF_XDP hardware PASS — 2026-10-22

Three sequential enp23s0→enp21s0 trials each delivered 10,000/10,000 frames
at requested 10,000pps: 60, 512 and 1514 bytes without FCS. Native zero-copy,
sequence/header validation, attached-pool final snapshot/ACK and cleanup pass.
Independent replay of raw telemetry confirms checkedEOF deltas 0/0/10000 per
trial, zero FPGA cause/error/overflow deltas and no NIC counter reset or new
error/drop. Missing, duplicate and reordered sequences are zero.

The collector now records all active per-device NM profiles before validation;
planner and restoration checks reject missing, extra, changed, misbound or
unsupported profiles. Offline one/two/three-profile cases, rejection controls,
partial-collection retention and transaction timeout regressions pass. Physical
runs restored both original active profiles; related profile file hashes and
ring settings match before/after. All twelve temporary actions were undone in
each run, independent restoration passes, and all three shared leases are released.
No FPGA image, persistent profile, management or Booster changes were made.
Deployed script hashes match the local sources. Earlier failures remain retained.

Scope: 30,000 total finite, sequential, one-way frames. Requested pacing is not
calibrated wire-rate measurement. Sustained, simultaneous AF_XDP streams,
full eleven-port and SoC coexistence qualification remain pending. Next prepare
bounded higher-rate profiles and rejection controls before staged hardware tests.
[Raw evidence and independently checked summary](evidence/ekf-quiesced-10k-matrix-hardware-2026-10-22/summary.json).
