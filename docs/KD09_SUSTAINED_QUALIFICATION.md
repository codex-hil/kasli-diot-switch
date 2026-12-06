# KD09 sustained qualification admission

Status: PURE CONTRACT TESTED OFFLINE / HARDWARE NOT RUN. Three physical SFP ports, CPU disabled. Current frozen native receiver proves finite2x100 fan-in with20s observation; it does not generate20s traffic. Do not relabel that as sustained throughput. Full11-port/CPU/SoC remains separate.

## Evidence motivating next phase

Two independently replayed pressure runs reached pending>free at output0. First unsafe142/143 and152/153 words; terminal reject174/190 after47cycles and152/190 after37cycles respectively. The first run includes credit notification32cycles after unsafe; the second none in that interval. These are queue records, not source wire timestamps. Different loss counts93and96 and bounded background2and10 do not establish exact per-frame attribution. No queue-size change justified by this comparison alone.

Attached recovery proved two byte-exact frames before teardown, with frozen history and no new local link/reset/inactive/overflow. Teardown subsequently invalidates history: every future traffic interval needs settled baseline AFTER attach, final counters BEFORE detach, and separate postcleanup state.

## Sequence

1. Develop a separate sustained contract and host adapter offline; reuse the pinned single-source receiver where its existing100000-count API suffices. Keep existing finite receiver binaries/profiles immutable. Native READY/FINISHED/ACK ownership, interface identity, source integrity and cleanup semantics remain mandatory.
2. Bounded software qualification: 1s generator then5s generator, one fixed attempt per admitted profile. Test generated/received sequence conservation per source, duplicates/reorder/corruption, counter reset, partial startup, crash, deadline exhaustion, foreign XDP owner and cleanup-unknown lease retention. Reject unbounded background; do not increase16-frame bound just to pass longer runs.
3. Hardware admission only after compiled native artifacts, negative-path tests and frozen manifest pass. Use sorted EKF+DIOT local and remote board leases. Preserve management/other boards. No reset/programming/RSS or link tuning needed for this change.
4. First physical profile: a single source,1514B, requested20kpps,1s offered traffic. Then qualify5s only after reviewing the first result. Actual NIC/source count and elapsed generator time must be recorded; requested pps is not measured wire pacing. Stop after first failed profile, preserve evidence and diagnose offline.
5. Subsequent separate stages: bidirectional independent flows, frame sizes60/512/1514B, then two-to-one pressure with bounded recovery. Three ports cannot provide two disjoint physical pairs; CPU integration needs its own qualification. High-rate60B requires packet-rate validation (~1.488Mframes/s line rate), not merely iperf bandwidth.

## Timing and resource gates

Retain existing20s receive/10s ACK/9s software guard for finite profiles. A5s offered run may not fit all current baseline/history/final/recovery phases: derive explicit monotonic admission before any hardware launch. If a separate native profile requires different windows, pin and test it independently; never silently extend existing deadlines. Do not promise full history if UART capture cannot finish before ACK reserve.

Native counters and FPGA RX/TX/errors/overflow must be read while same receiver remains attached. Require no unexpected RXCRC/PHY/revert/drop, link/reset or counter changes. Uncongested stage requires zero missing/duplicate/malformed/reordered frames and zero output overflow. Pressure stage reports loss and queue counters separately with bounded background, plus recovery byte proof. Missing/error state is failure, not zero.

Finite success does not qualify sustained performance. Sustained success on three SFPs does not qualify all physical ports, CPU, combined SoC resource use or full subsystem timing.

## Contract checkpoint

`scripts/kd09_sustained_contract.py` closes1s/20000 and5s/100000 single-source1514B profiles. Existing single-source native SHA8587f347ced96fee1416e42578a4980674c201b9f6df7331b1bb77e7aa8633b6 already supports these counts; the2x100 limit belongs to the two-source receiver. No binary rebuild/change needed merely for these counts. Native receive20s/ACK10s retained. Admission budgets offered duration+2s host allowance+1s drain+4s snapshot+300ms reserve; no attached10s-history/recovery phase included. Actual generator elapsed must be at least95% nominal and at most nominal+2s; this is an explicit host-duration criterion, not calibrated wire rate. Background bound remains16. Pure positive1s/5s and20negative admission/accounting cases passed. This does not qualify native transcript/lifecycle, raw statistics, generator evidence or hardware; those are required next.

## Single-source adapter checkpoint

`kd09_single_transcript.py` strictly checks ordered ownership/deadline/READY/FINISHED/privateACK/result output from the unchanged native. Positive20k/100k and22negative synthetic transcript cases pass. Five mocked existing lifecycle cases pass: foreign initial owner, crash with own cleanup, foreign replacement rejected by atomic-helper assumption, partial startup without guessed cleanup, unknown final inspection. These are not real process/atomic cleanup proofs. A future live wrapper must map restoration failures to lease retention. Next: connect generator/actual monotonic admission/native adapter to bounded executor and test complete failure paths; compiled packet fixtures and frozen deployment still required before hardware.

## Coupled executor checkpoint

`kd09_single_executor.py` sequences leases/static/queue proof, native readiness, attached baseline, actual monotonic generation admission, FINISHED, raw KD09 final counters, owner/time-checked privateACK, strict native results, owned cleanup and independent grade. Synthetic UART+mockedI/O success and13failure variants pass; unknown cancellation/cleanup raisesCleanupUnknown requiring caller lease retention. Four suites pass. No live backend exists for this executor yet. Backend still must prove settled fresh baseline, bounded process groups/private pipes, real generator statistics and atomic owned cancellation. No claim of tested OS process cleanup or sustained hardware. Next: native20k/100k compiled sequence fixtures and real bounded backend qualification; keep hardware admission closed until frozen bundle and coupled negative tests pass.

## Compiled fixture and process transport checkpoint

Native scorer header compiled with GCC, strict warnings and ASan/UBSan:20k/100k each complete plus missing/duplicate/reorder/wrong-source/length/out-of-range/zero-sequence cases PASS. Native AF_XDP binary unchanged. `kd09_owned_process.py` owns one child process group and privateACK pipe, bounds output/deadlines and drains stderr. Five real local subprocess tests PASS including exact nativeACK byteA, timeout cancellation, crashEOF, partiallineEOF and stderr drain. Transport alone does not authorize ACK or hardware: executor/livebackend must check FINISHED/owner/time and canonical leases. No live backend or frozen end-to-end deployment yet.

## Real child coupled checkpoint

Executor connected to actual localPythonchild/privateACK transport with synthetic UART/generator: success plus startupcrash/resulttimeout/duplicate/counterreset/foreignowner cases PASS. Seven regression suites PASS. `kd09_generator_evidence.normalize` validates archived pktgen kernel total(cbusy+didle)usec/count/errors/cleanup/tuple and command deadline independently. Busy+idle may differ from total by up to2us because kernel fields round separately (actual archived1000frame record total998082 vs7391+990690). This arithmetic tolerance does not change95%minimum offered-duration or upper deadline. Python command overhead cannot substitute for kernel offered duration. Live adapter must preserve raw generator record and actual command start/end alongside normalized duration (origin0 explicitly synthetic). Still no nativeAF_XDP/pktgen orHW run; implement liveadapter/freeze/review next.

## EKF adapter checkpoint

`kd09_single_live.SingleBackend` reuses existing static/queueproof/rawUART/NIC helpers and new bounded child transport. Root/exactEKFhost/canonicalremotelease/nativeSHA required; outer EKF+DIOT leases and frozenimage verified by future harness. Only1s20k accepted;5s rejected before paths/IO. Generator normalized from rawkernelruntime; attachedNIC snapshots checked; trailing/partialnativeoutput rejected. Cleanup stops ownchild and requires emptyXDP/pktgenabsence; foreign/residualXDP is never detached. Offline localfakechild success/trailing/partial/foreignACK plus5sclosure tests and eight suites PASS. NoHW orAF_XDP/pktgen run. Next freeze top-level one-shotrunner/deployment and test completeadmission/negativepaths; only then physical1s stage.

## Frozen first-stage package

`evidence/kd09-single-deployment-v1-2026-10-26/bundle.json` pins runner/scripts/native/libraries. Nine offline suites PASS; `evidence/kd09-single-qualification-v1-2026-10-26/result.json` pins manifest. Runner defaults todryrun; explicitexecute requirescanonicalFD0lease/root/exactEKFhost, checksallbundleSHA beforedevicecalls. Exactlyonefreshsourceproof andone20k1514B1sstage; no5sorFPGAprogramming. Cleanupunknown returns3 requiringouterleasesretained. Nextonephysicalattempt underexisting sortedlocalEKF+DIOT andremoteboardleases afteridentity/retainedKD09check; record failure withoutretry. Physicalsuccess mustbe independentlyrawreplayed before5sdecision. Nineoffline suites do not constitute nativeAF_XDP orwholehardwarewrapper success.

## First physical stage and failure diagnostics — 2026-10-27

ONEstage failed background22>16 despite native20000/20000lossless and kerneloffered1.000085s. DestinationNIC attached sample interval16.903528044s, rx20009 including4broadcast/5multicast; NICtx2broadcast. FPGA ingress[3,9,20010], selectedqueue native20001including1foreign. Different scopes/times prevent subtraction-based protocol attribution. No packetbytescapture, backgroundsource notidentified. No5s/retry/limitincrease.

Executor now writes `single-execution.json` in finally forsuccess/failure, retainingavailableadmission/generator/rawdiagnostics/ACKwritten/native/cleanup/error. Journalwritefailure doesnotmaskCleanupUnknown. Fournewreceipt tests and9suitesPASS offline. Originalfrozenphysicalbundle/results remainimmutable. Nextsafeoffline step: design passive per-interface packet-header capture underexisting leases toidentifybackground withoutchanging NICconfiguration; qualify itbefore anyhardwarecapture. Newexecutormustberefrozen/requalified beforefuturetraffic.

## Passive header diagnostic preparation — 2026-10-27

`kd09_passive_headers.py`: explicitexecute only, exactEKF/root/canonicalboardlease/NICMACgates; outerEKF+DIOTleasesrequired. AF_PACKETsocket boundseparatelyto3dedicatedNICs; no send/promiscuity/link/RSS/XDP/resetoperations. Maximum20s/256records, recv128B, archivefirst64B plusEthernet/VLAN/ARP/LLDP/EAPOL/IPv4/IPv6/ports/ICMPv6type wherepresent. Preservepackettype(direction), timestamps andper-socketdropcounts. It observes kernel-visibletraffic only, notallwiretraffic. Fourofflineparser/dryruntestsPASS; lifecycle/cap/deadline/errorcleanupmockedtests neededbeforehardware. NoHWcapturerunor5sstage.

## Idle passive physical observation

2026-10-27 one20s idlecapture:0frames, allsocketpackets0/drops0. Correctleasedhost/USB/NICidentity; noTX/config/FPGA/UART. Post3linksUP/promisc0/noXDP/nochildren,leasesreleased. Doesnotidentifybackground22 duringAF_XDP/pktgen stage. Nextoffline inspect lifecycle sideeffects and design boundedconcurrent observation withouttesttraffic; noautomatic trafficretry/5sstage/limitincrease. Evidence `evidence/kd09-passive-hardware-v1-2026-10-27/audit.json`.

## Lifecycle review and next diagnostic

Offline pinnedphysicalstaticreview1/2 PASS with no observed dynamicendpointdifferences. Generator sets explicitMAC/fixedIPv4/UDP, no userspaceARPlookup. Native driver-mode XDPattach,zerocopybind,detach may affect driver behavior; codeinspectiondoesnotprovephysicalcause. Added passivephaseanalyzer withordered same-clock attachbegin/ready/detachbegin/detached markers, rawheadercache check, drop/capvisibilitylimits andpositive/fourbadcasesPASS. Nohistoricalmarkersinvented.

Nextdiagnostic design: ONE bounded attach/idle/detach withouttestsequence orpktgen, underexistingleases, observerreadybeforeattach andcaptureafterdetach. Nativeinspection/lease/hash/owner/ACKdeadline/cleanupunknown retained. SelectedAF_XDPqueue redirectsareinvisibletoAF_PACKET, so merge nativepacketstatistics and qualify onlyobservedtraffic. Need offline runner/process/observer readiness andfailurecleanup tests beforephysicaldiagnostic. This isnotloadretry,not5sstage,anddoesnotalterbackground16.

## No-traffic lifecycle orchestration checkpoint

Optionalobserverreadyfile createdexclusively onlyafterall3socketsbound; defaultpreviouscapturebehaviorunchanged. `kd09_idle_lifecycle.execute` requiresobserverready+12sreserve, nativeidle1sdeadline/owner, FINISHED/privateACKwithin9s, nativekernelerror/cleanupchecks, emptyXDP, completedobserverphaseanalysis andpostcheck. No generatorinterface. Finally cancelsbothownedcomponents; unknowncleanupraisesCleanupUnknown+retainleasesreceipt. Success/sixnegative mockedcases andfourregressionsuitesPASS. NoHW; livebackend/commandpin/observerfileownership/fullprocessqualification/frozenrunner stillrequired. Nextsafeoffline implementclosed liveadapter usingexistingpinnednative andpassiveobserver, thenqualify boundedprocess/readiness/cleanup.

## Idle live adapter checkpoint

`kd09_idle_live.IdleBackend` closedcommand pinnednative `--execute enp21s0 1 1000`, nosequencearguments. Observerstart requiresfresh exclusiveprivate-directory readinessfile/rootowner/3NICs/sameclock timestamps/endreserve; actualchildexit/deadlinechecks. Nativeexactreadiness/FINISHED/privateACK/singlefinalresult/trailing/exit/emptyXDP, poststaticchecks andownedcomponentcleanup retained. Generatoroverride alwaysrejects. Three real-localfakechild cases (success,ownerfailure,forbiddengenerator) andfive suitesPASS. Tests replacehost/lease/static/NICqueries andsyntheticobserverend, notphysicalqualification. Nextfreeze one-shotno-trafficrunner/manifest andtestCLI/identity/refusal/cleanup beforeONEleaseddiagnostic.

## Frozen idle diagnostic package

`evidence/kd09-idle-deployment-v1-2026-10-27/bundle.json` pinsrunner/scripts/native/libraries; sevenofflinequalification suitesPASS. Runnerdefaults dryrun, explicitexecute exacthost/root/canonicalFD0lease/allSHA thenUSB/NIC/XDP/PCS checks. ONEIdleBackend execution, nativequeue1/1000ms/nosequence, passive20s. No prooftraffic orpktgen invocation inrunner; inheritedgeneratorAPIrejects. Outputreuse andwronglease/host refused. NextONEleasedphysicaldiagnostic, archivephaseheaders/nativecount/cleanup andindependentrawreplay. Noautorerun ifdiagnosticfails; priorloadFAIL22>16/no5sstage unchanged.

## Dedicated NIC isolation review

Latestarchivedbaseline disconnected/noUUID/noaddress onall3NICs; managed/autoconnectyes. Existingplanner yields12allowlisted reversibledeviceactions, but existing`require_baseline` rejectsdisconnectedstate duepossibleautoconnectduringrestore. Guardunchanged/noapply. Reviewandfourtest suitesPASS; evidence `evidence/kd09-quiesce-review-v1-2026-10-27`. Needseparatequalifieddisconnected-baselinerestorationdesign, no bypass. Officialruntime/permanent distinction: https://networkmanager.pages.freedesktop.org/NetworkManager/NetworkManager/nmcli.html . Managementrouteexclusion/freshidentity/installednmclihelp andallleases requiredbeforefutureapply.

## Disconnected restoration specification checkpoint

Separatepure `kd09_disconnected_restore.py`, nohardwareadmission/oldguardchange. Requires two matchingaddresslessdisconnectedbaselines, noUUID/activeprofiles, exactobservedkernelIPv6multicastrouteff00::/8 only, independentmanagementrouteoutside3NICs. Strictrestore rejectsnewactivation/address/route/policy/profilebytes/managementchanges; requires twofreshpostobservations infutureharness. Fiveoffline suitesPASS. Initialtestfailurefromwrongno-IPv6routeassumption retainedunderattempt1, fixedtoexactarchivedkernelroute. Syntheticmanagementplaceholder isnotactualroutingproof. Nextcoupleexistingjournaledrollbackengine tothisspec withtimeout/cancellation/partialrestore/observerfailuretests beforeliveadapter/freeze; noEKFapply/trafficretry/5sstage.

## Disconnected transaction checkpoint

`kd09_disconnected_transaction.execute` composesseparatespec withunchangedjournalengine, twofreshbaselineobservations/profilehash/managementmatch, strict twoorderedpostrestoreobservations. Timeout/cancel/quietfailure/observerfailure/undofailure/stale/newactivation/profilechange/managementreject/existingjournal/diskfailure testsPASS. Allattemptedwritesreverse-rolledback; unknownrestore retainsleases. Fiveoffline suitesPASS. Fakecallbacks only; noNM/sysctl/HW. Nextsafeoffline closedliveobservation/applyadapter withfreshmanagementrouteidentity, actualboundedreadback, receiptfsync andpostrestoreobservation spacing; qualifybeforefreeze/no-trafficphysicaldiagnostic. Oldbaselineguardunchanged.

## Disconnected I/O adapter checkpoint

Dependency-injected `kd09_disconnected_io` composesexistingcommandallowlist/readbacks withindependentmanagementroute+MAC+PCI+preferredsource guard beforeapply/undo, observed1sminimumspacing andfsyncedreceipts. Fixedcandidatepeer192.168.2.107 requiresactualSSHpeerverification beforefuturelivewiring. Tests rejectdedicated-managementroute/down/master/missingidentity/wrongpeer/source,routechangebeforewrite,trafficobserver andverifyspacing/durablereceipts. Four suitesPASS; noHW orlivecommandrunner. Nextsafeoffline wireboundedlivecollector/leasechecks/installednmclihelp admission andno-trafficobserver, fulltransactionmockqualification beforefreeze. Oldguardunchanged.

## Bounded collector wiring checkpoint

`kd09_disconnected_live.LiveCollector` checksroot/exactEKFhost/canonicalFD0lease/currentpreservedSSH_CONNECTIONpeer107server12,USB0403:6011,threeMAC+PCIidentities beforeoutputcreation. Commands useexistingwatch ownedgroup timeout6s (inventorybounded45s),archivedargv/start/end/result withfsync. Installednmcli version/devicehelp must containrequiredpolicywords; actualreadnotrunyet. Allnmconnectionfileshashedincludinggenericprofiles; secretsnotarchived. Fiveoffline suitesPASS. QuietKD09UART/passiveobserver callbacks andfrozenmutationharness stillpending; nolivecommandexecuted. Nextsafeoffline wireclosedno-trafficquiet/observerchecks+fullcoupledqualification beforefreeze. Oldbaselineguardunchanged.

## Quiet observer callbacks checkpoint

`kd09_quiet_observer` checksquiescedaddresslessNMmanagedno/autoconnectno/IPv6disabled; rawKD09freshvalidlinks7,zeroRX/TXoverflow/acceptedbytes/linkdown/reset/inactive andunchangedfaultstate. Fullpassive20suncappedzero-rows/packets/drops required; wholeintervalFPGA comparison spansobserverandfinal3sUARTcapture. No generator/AF_XDPcallback. SyntheticUART+fakecommands positive/sixfaultoffsets/stale/policy/fullsequence andsixsuitesPASS. Nohardwarepolicyapplyorquietclaim. Nextsafeoffline wirecollector+adapter+transaction+quietobserver inoneclosedrunner, qualifyrollbackonquiet/observerfailure andfreeze beforeONEleasedno-trafficquiesce/restorationdiagnostic.

## Frozen disconnected no-traffic diagnostic

`evidence/kd09-disconnected-deployment-v1-2026-10-27/bundle.json` pinsone-shotrunner/native/scripts/libraries. Tenoffline suitesPASS; fulladapter/allowlist/journal/quietobserver syntheticcoupling passesnormal and12ambiguousapplytimeouts pluskernelobserverfailure, withreversefullrollback. CLIdefaults dryrun/wronghostlease/overwrite refusal. Signalsets cancellationflag so rollbackignorescancellation. Exactlyonefreshdisconnectedquiesce/20squietobserve/strictdouble-restoration attempt, noAF_XDP/prooftraffic/pktgen/FPGAwrites. Outerleases andpreservedactualSSH_CONNECTION required. IfNMactivatesduringrestore, strictfailure/retainleases ratherthanguessedrepair. NextONEleasedphysicaldiagnostic; noautomaticretry.

## Mixed baseline review

Bothhashpinnedfreshbaselinesfromrejectedquiescetrial classifyNOT_ELIGIBLE forunchangedactive/disconnectedcontracts. No mixed-state restorationclaim. Newpure`kd09_baseline_stability` requires exactly3samples>=5sapart, matchingstrictobservedstate/profilehashes/managementidentity; allNM100connected foractive orall30disconnected fordisconnected. Repeated70connectingneveradmitted. Resultonlybaselinecandidate,notexecutionauthorization/noautoselect/noretry. Fiveclassifiercontrols+threesuitesPASSoffline. No thirdhistoricalsampleinvented. Nextsafeoffline readonlybackend/finitecommandbudget/frozenrunner qualification, thenONE3-sampleobservationwithoutmutations ifadmitted.

## Frozen read-only stability observation

`kd09_stability_live` allowlists onlyfreshinventoryhelper,nmclishow,managementroute/link queries. Mutationcommandsrejectedbeforedispatch. Remaining90scommandbudget clipsper-commandtimeoutandreserves2scleanup; excludesfinitefilehash/fsync/outerreadychecks, nohardtotalwallclaim. Exactly3snapshots>=5sapart; resultNO_STABLE orcandidateonly; noautomaticpolicyaction. FivesuitesPASS; package `evidence/kd09-stability-deployment-v1-2026-10-27/bundle.json`. NextONEleasedreadonlyobservation, preservefailure/noautorerun. Noquiesce/loadretry/5sstage/boundincrease.

## Separate configuration-restoration scope

Observedmixed30/70/70 cannotrestoreinflightDHCP. Newpure`kd09_fixture_policy` distinctconfiguration-only claim,always exact_runtime_restored=false. Oldguards/resultsunchanged. StrictstaticNIC/IPv6policy/qdisc/filter/profilebytes/managementidentity; onlylocalIPv6/noIPv4routes,knownoriginalprofiles. DynamicNMstate/UUID/addresschangesexplicit. Four suitesPASSinclcounterexampleoldexactrestoreFAIL vsnewconfigurationreport. NoHWadmission. Nextseparatejournaltransaction/quietfullcoupledqualification/freeze,noautorerun/loadretry/5s/boundincrease.

## Frozen configuration-only fixture diagnostic

Separate`kd09_fixture_transaction`/runner composesunchangedrollbackengine andquietobserver withconfiguration-onlyspec. Eightoffline suitesPASS: fullmixedbaselinecoupling,12ambiguouswriteundos,observer/kernelerrors,dynamicNMtransitionreport,restorationfaults/deploymentgates. InitialfakeIPv6disablemodel retainedattempt1/corrected toremoveLLaddresses; no productionquietrelaxation. Package `evidence/kd09-fixture-deployment-v1-2026-10-27/bundle.json` ONE20squiet/no-generatorquiesce/strictconfigurationrestore,exact_runtime_restoredfalse,notexactNMstateclaim. Oldguards/resultsremainunchanged. NextONEleasedphysicalconfigurationdiagnostic afterfreshidentity/policybaselines; unknownconfigurationrestorationretainleases/no guessedrepair. NoAF_XDP/loadretry/5s/boundincrease.

## Quiesced single-stage composition checkpoint

Newseparate`kd09_quiesced_transaction` declarestraffic20ktrial+1000RSScalibration+1000sourceproof, requiresfullquietbeforetrial, usesconfiguration-onlyrestoration andretainsleasesonchildcleanupunknown. `QuiescedSingle` enforcesquiescedpolicybeforeproof/beforenative, exactnativepin, samequeueproof, thenexistingSingleBackend/executor. Originalproofouter90s retainedviaexacthelper-onlyownedwatch/durablecommandreceipt; othercollectorcommands<=45s. Fiveoffline suitesPASS: quietpreventslaunch,wrongprofile/trialerror/cleanupunknown/restorefailure, proofbudgetguard. Fullstagecalibration/source/nativecoupledmock/frozenrunner stillpending; noHWadmission/no5s.

## Frozen quiesced first single stage

`evidence/kd09-quiesced-deployment-v1-2026-10-27/bundle.json`:ONEfixture-conditioned1s20k1514B@requested20kpps. Fullquiet20sprecondition,1000RSScalibration+1000freshsourceproof separatelybeforeattachedtrialbaseline. ClosedQuiescedSingle+SingleBackend/executor, background16/nativepins/RX20/ACK10/guard9/actualkernelgeneration unchanged. Tenoffline suitesPASS includingfullcal/proof/nativeexecutorcoupling andprelaunchrejections. No5sstage/autoretry, nohardwaretrafficthisstep. NextONEleasedphysicalstage afterfreshidentity/configbaseline, strictconfiguration/profile/managementrestore, rawreplay; childcleanupunknown retainsleases. Priorbackground22FAIL neverrewritten.

## Frozen5s stage qualification

`kd09_five_second` gates5s onactual1sauditSHA24b1e214... andresultsmanifestSHA94c39137... plusallrawresultfiles. Existing1sbackendremainsclosed; explicitFiveBackend/Stage allow100k1514B@requested20kpps, samepinnednative. QuiescedSingle refactoredprofile/backendhooks with1sregressionPASS; archived1spackageunchanged. 5sactualdeadlineadmission requires12.3sremaining, reject1nsinsufficient; nativeRX20s/ACK10s/guard9s/bg16 unchanged. Full100kexecutor/calibration/source coupling and10suitesPASS. Package `evidence/kd09-quiesced-five-deployment-v1-2026-10-27/bundle.json` includesreviewed1sevidence. NextONEleasedphysical100kstage+configurationrestore/rawreplay; no furtherstage orautoretry admitted.

##5s physical outcome

Traffic100k/100kPASS/rawreplay,5.000057s,background0. WholefrozentrialFAILprofileactivationguard: allowedbeforeactiveUUIDsetempty,aftertwoUUIDs. Keptleasesandperformedadditionalreadonlyverification: sameconfiguredprofilebytespresentbefore,allhashes/policy/managementrestored; releasedonlythen. No verdictrewrite/retry. Evidence`evidence/kd09-quiesced-five-hardware-v1-2026-10-27`. Nextoffline distinguishknownconfiguredinactiveprofilesfromunknownprofileswithbaselineUUID/interface/method/hashmetadata andnegativecases; nofurtherHWstageadmitted.

## Preconfigured inactive-profile eligibility

`kd09_configured_profiles` read-onlycatalogrecordsUUID,path,SHA,explicitNICbinding,methods/autoconnect only; secretsnotcopied, parseerrorssanitized. Neweligibilityrequirespretestcatalog anchoredtofullpretestfilehashes andunchangedposthashes, correctNIC,knownUUID/methods/runtimepolicy. Positiveconfigured-but-inactive andunknown/binding/hash/file/runtime/method/duplicate/symlinktestsPASS;3suitesPASS. Oldfrozenrestorationverifierand5swholeFAILunchanged. Nextsafeoffline capturecataloginnewobservation schema andcoupleversionedconfigurationverifier tothatpretestmetadata; fullnegativequalification beforeanynewHW. No furtherrate/trafficstageadmitted.

## Versioned catalog observation and restoration V2

`ProfiledAdapter` appendsconfiguredmetadata/version/phase toownedobservations andhashanchorscatalogbeforereturn; partial/racyobservation failsclosed. New`kd09_fixture_policy_v2` requirestruepreoperationphase/catalog, unchangedcatalog/filehashes, knownprofileNIC/methods plusalllocalnetwork/static/managementchecks. FivesuitesPASS; nineV2negativecasesinclmissing/version/phase/catalog/hash/binding/method/management/globalroute. TestpositiveusesexplicitSYNTHETICcatalogderivedfromarchivedshapes, notretroactivehistoricalbaseline. Firsttestbindingguesserrorretainedattempt1/fixedmodelonly. Old5swholeFAILunchanged. Nextsafeoffline livecatalogcollector+V2transactioncoupledrollbackqualification,thenfreeze no-trafficV2validation; no trafficretry yet.

## Frozen no-generator V2 catalog validation

ProfiledCollector/Adapter wiredtoV2transaction: preoperationcatalogversion/phase/hash required, matchingtwobaselinecatalogs, strict2postconfig/knownconfiguredactivation checks. Fullfakeallowlist/journal/rawquietcouplingnormal+12timeouts/observer/kernelfailures andnewactiveknown/unknown/hash/rollback testsPASS. EightsuitesPASS; package `evidence/kd09-fixture-v2-deployment-v1-2026-10-27/bundle.json`. NextONEleasedno-generatorquiesce/20squiet/restoreV2validation; no100ktrafficretry oroldverdictrewrite. Unknownrestore retainsleases.

### 2026-10-27: offline 80kpps candidate

`kd09_high_rate_candidate.py` verifies pinned 5s traffic evidence and every raw
result, plus the independently successful no-generator V2 fixture. It preserves
`REPLAYED_100K_TRAFFIC_PASS_WHOLE_TRIAL_FAIL_RESTORATION`; the later fixture
does not retroactively change that verdict.

Candidate: 100000 x 1514 B at requested 80000 pps, nominal 1.25 s;
theoretical Ethernet occupancy including FCS/preamble/IFG is 984320000 bps.
This is not measured wire pacing. Keep 20s receive, 10s native ACK, 9s software
ACK guard, background bound16 and one attempt. Calibration/source proof add
2000 frames outside the trial baseline. Required remaining receive budget is
8.55s. No executable profile or hardware admission was added. Next gate is
V2 traffic transaction/rollback and executor qualification, then deployment
freeze before a physical attempt. Five new negative/positive tests and five
legacy 5s tests PASS. Evidence: `evidence/kd09-high-rate-candidate-v1-2026-10-27`.
No hardware access, programming, reset or network configuration this checkpoint.

### 2026-10-27: 80kpps V2 traffic coupling, offline

The closed `kd09-single-80k-100k` plan now normalizes through the existing
single-source executor/grade. Legacy 1s/5s plan values are unchanged. The
`reviewed_1s` argument is a normalization guard, not hardware authorization:
`HighRateStage`/`HighRateBackend` independently verify both pinned physical
prerequisites before use. No live CLI/deployment is admitted at this checkpoint.

`kd09_high_rate_transaction.py` uses genuine preoperation-catalog V2 baseline
and restore policy, requires full quiet observation before the traffic callback,
checks the closed 100k receipt and reverses all attempted changes. Unknown child
cleanup retains leases even when configuration restoration passes. Missing
catalog prevents mutation; quiet failure prevents traffic; changed profile bytes,
unknown UUID and failed undo retain leases. Exact transient runtime restoration
is never claimed. Original 5s whole FAIL remains unchanged.

19 high-rate tests PASS, including real single executor with synthetic raw KD09
counters/native transcript, duration/background/loss rejection, both prerequisite
gates, V2 journal rollback and child-unknown handling. Legacy 5s (5 tests) and V2
fixture (3 tests) PASS. These are offline tests, not physical traffic results.
Evidence: `evidence/kd09-high-rate-coupling-v1-2026-10-27`.
Next: full calibration/source-proof/quiet-stage coupling and frozen V2 live
runner/deployment qualification before ONE leased physical attempt. No hardware,
UART, network configuration, reset or programming occurred in this checkpoint.

### 2026-10-27: full 80kpps stage and deployment frozen

Full mocked command/receiver stage now covers calibration, RSS queue, source
proof and actual single executor at the closed 80kpps tuple. Rejected policy,
calibration, queue, proof process/proof and native failures are covered. 21 tests
PASS plus deployment integrity, dry run, overwrite/wrong-host/wrong-lease refusals.
The existing finite pktgen helper accepts 100000/1514/80000 without modification;
no native receiver or FPGA artifact change is needed.

`kd09_high_rate_runner.py` wires ProfiledCollector and V2 traffic transaction,
checks host/USB/NIC/native manifests and retained KD09 readiness under canonical
lease, and retains leases on unknown cleanup. Frozen manifest is
`evidence/kd09-high-rate-deployment-v1-2026-10-27/bundle.json`; full deployment
includes both original prerequisite raw archives. Qualification evidence is
`evidence/kd09-high-rate-qualification-v1-2026-10-27/tests.txt`.

Next approved step: ONE physical leased execution, after fresh ownership/identity
and management checks, then raw replay and cleanup inspection. No automatic
retry; no FPGA programming/reset. No physical test occurred in this checkpoint.

### 2026-10-27: physical admission deferred by shared lease

Local sorted EKF/DIOT lease acquisition returned75 before SSH; no hardware,
UART, network or configuration access occurred. Lease availability check is
recorded in `evidence/kd09-high-rate-audit-offline-v1-2026-10-27/lease-check.json`.

Added independent `audit_kd09_high_rate.py`: archived raw hashes, genuine V2
catalog baseline/restore, quiet capture, native transcript/owner/ACK, kernel
runtime, FPGA deltas, source proof, final XDP/process/NIC and lease release.
Two historical negative regressions PASS: the old 5s trial without preoperation
catalog is rejected; no-generator V2 cannot become a higher-rate traffic PASS.
This is offline replay development; no new physical result exists. Frozen
1255-file deployment remains unchanged. Next: one leased physical attempt when
available, followed by raw replay; preserve any failure and do not retry for PASS.

### 2026-10-27: ONE 80kpps V2 physical PASS

100000/1000001514B, no loss/sequence/native/CRC/PHY error, RX[0,0,100000],
TXoverflow0/background0/no new link/reset/inactive. Kernel elapsed1.250368s.
Full20s quiet and12undo/2V2configuration/catalog/profilebytes/managementchecks
PASS. Independent raw replay PASS; final clean, leases released/reacquired.
Evidence `evidence/kd09-high-rate-hardware-v1-2026-10-27/README.md`.
No FPGA writes/reset; old5swholeFAIL retained. Finite1.25s traffic result only,
not measured independent wire pacing or long-duration/full11/CPU signoff.
Next safe offline work: compare RX-spacing diagnostics with5s20k evidence and
qualify bounded longer-duration design; no identical trial retry for PASS.

### 2026-10-27: pinned RX-spacing comparison and longer-stage design

Offline raw-manifest verification compared two100k runs. At20kpps, RX pairs
in bins<2000/[2000,3125)/[3125,5000)/[5000,6250)/>=6250 cycles were
145/2/22/48965/50865. At80kpps they were99745/246/7/0/1. Both99999pairs,
100000matchingEOF, no RX-spacing invalidations/errors. Nominal intervals at
125MHz are6250 and1562.5cycles. Kernel averages are19999.772 and79976.455pps;
these are calculated from pktgen elapsed, not independently measured wire pacing.
No lifetime-minimum attribution or causal loss repair claim. Old5swholeFAIL remains.

Design frozen as OFFLINE_ONLY in
`evidence/kd09-spacing-comparison-v1-2026-10-27/longer-stage-design.json`:
8000001514B@80000pps nominal10s, special35s private-ACK native receive, unchanged
10s native ACK/9s software guard, minimum remaining receive17.3s, same V2fixture,
20squiet and1000cal+1000proof. Generic generator still rejects800000 (verified).
The source native CLI has a dedicated800000/1514/queue1or2/35s branch, but its
pinned-binary behavior and new single-source generator/contract/transcript/outer
budgets require qualification. No live plan/generator guard was relaxed.
Next safe offline work: implement separate closed longer-stage generator and
contract, verify native special tuple and full failure coupling, then freeze a new
deployment before ONE physical attempt. No hardware accessed this checkpoint.

### 2026-10-27: closed longer-stage generator, offline

`kd09_long_generator_profile.py` adds only explicit profile
`kd09-single-800k-80k-10s` to the pktgen helper: enp23s0->enp21s0,
mode single, exact integer800000/1514/80000. Generic100000 limit unchanged.
Wrong pair/mode/count/size/rate/bool rejected; dry run creates no result/device
side effect. Four tests PASS; legacy pktgen limit regression PASS.
Pinned receiver8587f347... was run locally ONLY with `--self-test`, which exits
before socket/BPF/device actions. Its built-in special800000/1514/queue1or2/
privateACK35s and negative tuple/descriptor/detach checks PASS. This is native
software qualification, not physical RX/sequence throughput proof.

Evidence `evidence/kd09-long-generator-offline-v1-2026-10-27`.
No executable whole long-stage contract/deployment/HW admission yet. Next safe
step: separate35s contract/transcript/owned-process deadline and generator runtime
qualification, then V2 whole-stage rollback coupling. No HW accessed.

### 2026-10-27: longer-stage contract/transcript budgets, offline

Closed `kd09-single-800k-80k-10s` plan normalizes800000/1514/80000,
nominal10s, special35s receive, unchanged10s native ACK/9s software guard.
Minimum remaining receive17.3s; generator command timeout12s. Existing1s/5s/
100k80k plans unchanged. Normalization review flag is not whole-stage HW admission.
Four tests PASS: real single executor with synthetic native800k/rawKD09 counters,
35sFINISHED/ACK,17.3s exact admission boundary, lateACK/duplicate/crash/reset/
foreignowner rejection, kernel10s versus command11s separation, shortburst and
overlong kernel rejection. Legacy sustained-contract and5s tests PASS.
Evidence `evidence/kd09-long-contract-offline-v1-2026-10-27`.

No native binary change/HW access. Whole long-stage backend not wired: inherited
SingleBackend.generate omits explicit long profile and must NOT be used as-is.
Next safe offline work: separate prerequisite-pinned backend passing explicit
long generator profile,35s owned-process budgets and V2 whole-stage/rollback
coupling. Freeze and qualification still required before any physical attempt.

### 2026-10-27: long backend and V2 whole-stage coupling, offline

`LongBackend` independently pins the physical100k80k V2 audit and all raw
results; changed evidence blocks construction. Generator command explicitly
passes the closed long profile with12s command budget. Existing SingleBackend
owned receiver uses plan35s deadline and unchanged9s ACK guard; no fixed20s
outer process deadline applies to that transport. Source proof remains unchanged.
`LongStage` rechecks prerequisite before calibration/proof and backend creation.
Separate long V2 transaction requires800k receipt and retains leases on unknown
child cleanup or failed configuration restoration.

18 tests PASS across long generator/contract/backend/full mocked cal-proof-
executor/V2 rollback. Initial full-stage model erroneously retained sent100000;
actual grade rejected it, log preserved as attempt1-tests.txt. Corrected synthetic
model only, no production guard relaxation or physical retry. Evidence
`evidence/kd09-long-coupling-offline-v1-2026-10-27`.
No HW/native binary change. Next safe offline step: freeze long V2 runner and
deployment, qualify hash/context gates and independent800k raw replay before
ONE leased physical attempt. No long-stage HW admission at this checkpoint.

### 2026-10-27: long-stage runner/deployment frozen, offline

`kd09_long_runner.py` wires prerequisite-pinned LongStage, ProfiledCollector
and long V2 transaction; one800k trial/1000cal/1000proof, no FPGA writes/reset.
Context/native/host/USB/NIC/readiness/hash checks remain enforced, unknown cleanup
retains leases. Frozen package includes physical100k80k prerequisite raw archive.
18 long tests plus deployment hash/dryrun/overwrite/wronghost/lease checks PASS;
two independent reviewer negative cases PASS (100k80k and no-generator fixture
cannot become800k traffic PASS). These are offline qualification only.
Manifest `evidence/kd09-long-deployment-v1-2026-10-27/bundle.json`.
Logs `evidence/kd09-long-qualification-v1-2026-10-27`.
Next approved safe step: ONE leased physical8000001514B@requested80kpps nominal10s,
35s receive,20s quiet, same V2 restore; fresh identity/ownership/management first,
then independent raw replay/cleanup. No automatic retry or wire-rate signoff claim.

### 2026-10-27: ONE long800k V2 physical PASS

800000/8000001514B,0loss/sequence/native/CRC/PHYerror,rawRX[0,0,800000],
TXoverflow0/background0/no new link/reset/inactive. Kernelelapsed10.000261s,
requested80kpps.35sreceive/privateACK;full20squiet/12undo/2V2catalog/profilebytes/
managementrestorePASS;exactruntimefalse. Independent raw replay PASS. Finalclean,
allleasesreleased/localreacquirePASS;noFPGAwrite/reset or old5sFAILrewrite.
Evidence `evidence/kd09-long-hardware-v1-2026-10-27/README.md`.
NextsafeOFFLINE compareRXspacing/accounting and review remainingmultiport
qualification requirements. No identical physical retry; finite10s single-source
only, no independentwiretiming/full11/CPU/bidirectional signoff.

### 2026-10-27: long spacing and remaining multiport review

Pinned audit+raw SHA verification compares all three runs. Long80k has799999pairs,
100%matching800000EOF, no spacingerrors/invalidations; bins<2000/[2000,3125)/
[3125,5000)/[5000,6250)/>=6250 cycles:798041/1897/50/0/11.
Calculated kernelaverage79997.912pps; localcycles not calibrated wiretimestamps.
Evidence `evidence/kd09-long-spacing-review-v1-2026-10-27/comparison.json`.

Remaining nextcandidate is three-portcyclic800k/source,2.4Mtotal at80kpps/source,
10snominal. Existing cycle tuple in afxdp_sustained_plan matches topology, but
its old adapter is not automatically KD09/V2-qualified. Requiredgates and scope
are in multiport-review.json:3freshsourceproofs,3ownedprivateACK receivers,
minactualdeadline/allfinalcapturebudget,per-source/per-portconservation,V2quiet/
rollback and partialstart/cancellation negatives. Two-to-one2x80k would intentionally
oversubscribe oneegress and needs separate pressure accounting. Full11/CPU and
calibratedwiretiming remain deferred. NextsafeOFFLINE inspect/reuse group adapter
against these gates before implementation/freeze; no new physical admission.
No HW accessed or previous result changed this checkpoint.

### 2026-10-27: group adapter gap and separate KD09 cycle time gate

Reviewed legacy afxdp_group_executor/barrier/sustained_plan. It tracks per-member
owner/ifindex and refuses foreign detach; partial startup cleanup exists. But generic
barrier allows4s remaining and10s ACK, generator_group_check validates count/size
without parsing kernel runtime, and explicit diagnostics hook isKD07-only. These
cannot automatically establish KD09/V2 physical qualification. Legacy code unchanged.

New pure `kd09_cycle_deadlines.py`: exact3NIC deadlines/3distinct observed owners,
maximum RX deadline skew1s, minimum common13.3s remaining (12scommand+1sdrain+
.3reserve), shared final capture6s +.3reserve before earliest9sACK limit. Final
admission rechecks actualtime/owners and rejects altered receipt. Four boundary/
skew/missing/foreign/late/changedreceipt tests PASS. Six-second shared capture is
an enforced proposed upper budget, not demonstrated hardware capture performance;
future adapter must fail safely if capture cannot finish. No new HW admission.
Evidence `evidence/kd09-cycle-deadlines-offline-v1-2026-10-27`.
NextsafeOFFLINE kernel-runtime/per-source800ksequence and KD09conservation gate,
then3ownedreceiver/V2wholecallback wiring and partialstart/cancel tests beforefreeze.
No hardware access, resets, NICchanges or old adapter behavior changes.

### 2026-10-27: cycle per-source runtime/conservation, offline

New pure kd09_cycle_accounting.py verifies exact cyclic3source generator tuple,
three distinct per-source kernel result records, count800k/1514B/errors0 and
kernel9.5..12s runtime for EACH source, <=wholecommand<=12s, busy+idle rounding
within2us. Command overhead cannot hide a source shortburst. No wirepacingclaim.
Conservation requires three complete lossless800ksequence results, independently
proven one-to-one bankmap0/1/2, RX>=800k EACHport, totalbackground<=16, TXoverflow0
and clean link/reset. Deficit on one bank cannot be canceled by surplus elsewhere.
Two testmethods with positive/negative subcases plus4deadline tests PASS (6total).
Evidence `evidence/kd09-cycle-accounting-offline-v1-2026-10-27`.
Still pure accounting, not full nativeCRC/owner/ACK/NIC/rawKD09/V2 proof. Nextsafe
OFFLINE three-ownedreceiver lifecycle/partialstart/cancel coupling with these gates,
then V2 fixture/rollback adapter and frozen qualification before any physicalcycle.
No hardware access or existing group adapter behavior changes this checkpoint.

### 2026-10-27: injected three-receiver lifecycle, offline

New kd09_cycle_executor.py couples deadline/runtime/conservation gates through
injected backend callbacks. Start intent tracked before each callback; partial
start/cancel/foreignowner prevents generator, reverse cancel_attempt covers every
attempted destination. Final attached rawvalidation occurs beforeACK; actualtime
and allowners rechecked before each privateACK. Unknown childcleanup retainsleases.
10distincttests PASS across lifecycle/accounting/deadlines; positive synthetic2.4M,
partialstart/cancel/preflight/foreign no-generation, latefinal/rawfailure noACK,
unknowncleanupretention. Evidence kd09-cycle-lifecycle-offline-v1-2026-10-27.
No live adapter: validate_attached and cancel_attempt contracts still require real
native/rawKD09/NIC and owned-only partialchild implementation. Backend save must
persist receipt. NextsafeOFFLINE real injected/native transport adapter tests and
V2wholefixture rollback coupling; no physicalcycle/deploymentadmission yet.

### 2026-10-27: real owned pipe transport, offline

kd09_cycle_transport.py wraps existing OwnedProcess and strict800k Transcript for
three unique dedicated destinations. Tracks start attempts before process creation,
validates owner/ifindex/readiness, nativeFINISHED, actualACK owner/time, sequence/
kernelstats, EOF/returncode/no trailing output. Cancellation addresses only owned
attempts; management destination rejected. No NIC/BPF/liveboard commands supplied.
12tests PASS including3actual localPythonchild/privatepipe roundtrips and badsecond
identity cleanup of all spawned children. Syntheticpayload/native-compatible text
only, not nativeAF_XDP throughput or realboard proof. Evidence
`evidence/kd09-cycle-transport-offline-v1-2026-10-27`.
No HW accessed. NextsafeOFFLINE integrate transport into cyclebackend with actual
rawKD09/NIC/owner callbacks and V2fixture rollback; tests must include unknown
childcleanup propagation and partialstarts beforedeploymentfreeze/HWadmission.

### 2026-10-27: cycle lifecycle + V2 journal coupling, offline

kd09_cycle_transaction.py requires exact cycle receipt/2.4M lossless accounting,
3000cal+3000proof and affirmative child cleanup before converting it into generic
bounded-test success. Missing or true retain_leases becomes CleanupUnknown,
retained even after successful V2 configuration restoration. Requires fullquiet;
all attempted configuration writes reverse through existing durable journal.
17tests PASS across cycle suites. New integration runs actual injected cycle
executor inside real V2 journal with syntheticboardcallbacks:2.4Mpositive,
partialstart/cancel/rawfailure/wrongreceipt,quiet/observer/timeout preventingload,
unknownchild/missingcleanupretention,profilehash/unknownUUID/undofailure retention.
Initialmissinggenericpassfield correctlyFAIL+rollback;adapter conversion fixed
after strictreceiptchecks, attempt1 log retained. No productionguards relaxed.
Evidence `evidence/kd09-cycle-v2-coupling-offline-v1-2026-10-27`.
No HW access. Remaining livecyclebackend must collect3freshproofs and coherent
rawKD09/NIC/owner observations within enforcedfinalbudget, persist child receipts,
then independently qualify beforefreeze/physicaladmission.

### 2026-10-27: attached raw KD09/allNIC validator, offline

kd09_cycle_observation.py validates CRC/schema/freshness via existing KD09 raw
provider, independentRX/TXcounter deltas and link/reset/inactive history; all3NIC
before/after identity/owner/actualtime/unchangedcounter schema/noerrors. Requires
bijective3sourcebank map. Returns observation/accounting inputs, NOTtrafficPASS.
20cycle-suite tests PASS: actual retained single-source800k raw packets decode to
[0,0,800000], intentionally not fabricated cyclic evidence. NIC rows in this test
are explicitly synthetic. CorruptedCRC/stalecapture/newreset,foreignowner/interface,
early/lateNICsnapshot,error/decreasedcounter/missingNIC rejected.
Evidence `evidence/kd09-cycle-observation-offline-v1-2026-10-27`.
No HW access. Remaining liveadapter collects3freshsourceproofs, ownership and
sharedraw/NIC capturewithin6s finalbudget, feeds this validator and transport,
persistsfailure/successreceipts. NextsafeOFFLINE callbackwiring+fullinjectedstage
qualification, thenfreeze/contextgates beforeONEphysicalcycle.

### 2026-10-27: three-source proof archive gate, offline

kd09_cycle_proofs.py composes existing full KD09source_proof independently for
all3cyclicpairs, requires distinctdirectories and queue1or2, pins each archive's
files/bank/destination and originalsummarymtime. Recheck beforeuse rejects age>
5min, changed originalmtime/filebytes/mapping/missingarchive; receiptcreation
cannot extend originalproofvalidity. Tests use explicitlysyntheticfiles/injected
review, not invented physicalproofs.22cycle-suite tests PASS.
Evidence `evidence/kd09-cycle-proofs-offline-v1-2026-10-27`.
No newhardwareproofs/liveadapter/admission. NextsafeOFFLINE livecyclecallback
composition: actual3proof collection, gate/recheck atpreflight andbeforegenerator,
ownedtransport/FPGA+allNICsnapshot/explicitcyclegenerator, durablefailure receipts,
then full V2stage/mockfailurequalification beforefreeze. Existingphysicalproofs
are not reused as fresh. No HW accessed thischeckpoint.

### 2026-10-27: cycle backend composition, offline

kd09_cycle_backend.py composes sourceproofgate/recheck, pinnednative/ownerXDP
checks,three ownedtransport starts,sharedbaseline/final captures,explicitcycle
max-80k-10s generator, rawKD09/allNICvalidator and durablestartintents/lines/
cycle-result. Deadline/ACK/accounting run through existing injectedcycleexecutor.
Station I/O remains injected: assert_lease/policy/inspect/capture/tool/cleanup must
be implemented and bounded for real host. No CLI/HWadmission yet.
25cycle-suite tests PASS. Three new wholecomposition cases use explicitlysynthetic
I/O+transport and patchedproof/rawvalidator (those separately tested):positive2.4M,
secondpartialstartnogenerator/twocancellations,unknowncleanupretainsandsaves.
Evidence `evidence/kd09-cycle-backend-offline-v1-2026-10-27`.
NextsafeOFFLINE stationI/O collector adapter:boundedsharedraw+3NICcapture within6s,
canonicalroot/lease/host identity,3actualcal/proof collection,ownedonlycleanup;
then fullV2stage/frozencontext/hashqualificationbeforeONEphysicalcycle.
No HW accessed, no new measured cyclictraffic claim.

### 2026-10-27: leased station I/O and whole capture budget, offline

StationIO uses existing collector.check_lease/bounded for everycommand; collector
already enforces root/exacthost/canonicalFD0/USB/NICidentity. Sharedcapture keeps
ONE6sdeadline across3initialownerinspections,3sKD09rawcapture,3NICstats and3post
ownerinspections; eachcommand receives remainingbudget, overrunrejects. No timing
performance claim: tested via injectedclock/commandfake+archivedsingle rawcapture.
Cleanup verifies3XDPempty/pktgenabsent/PCSready/quiescentpolicy, noforeigndetach.
Backend now rechecks fullgeneratorbudget AFTERproof/policy overhead, beforeload.
27cycle-suite tests PASS incl missinglease/foreignowner/totalbudget rejection.
Evidence `evidence/kd09-cycle-station-io-offline-v1-2026-10-27`.
No HW access/admission. NextsafeOFFLINE actual3calibration/sourceproofcollector
andV2stage wrapper thenfullstage/context/deploymentfreeze beforeONEphysicalcycle.

### 2026-10-27: three calibration/proof collector and V2 cycle runner, offline

CycleStage pins successful long800k physicalaudit/rawarchive, collects exactly3
1000frame60B calibration and3independent1000frame sourceproofs using correct
BANKS/source/destination. Each proof command receipt is renamed uniquely rather
than overwritten. Policy checked beforeeachpair andbeforebackend; noRSS tuning.
Backend proofreview/recheck applies original5min age beforeloads.

29cycle-suite tests PASS plus deploymentintegrity/dryrun/overwrite/wronghost/lease
refusals. Newstage positive uses syntheticcommands/injectedproofreview+backend;
queue/prooffailure prevents cyclelaunch. Real station hardware not accessed.
kd09_cycle_runner.py wires ProfiledCollector/StationIO/CycleStage/V2transaction;
preparer includes pinnedlongrawprerequisite,2.4Mtrial+6000cal/proofframes,ONEattempt.
Evidence `evidence/kd09-cycle-stage-offline-v1-2026-10-27`.
NextsafeOFFLINE independentcyclicrawreviewer (three native transcripts,proofs,
generator,sharedcaptures,V2restore/cleanup) thenfreeze finalpackage andcontextgates
beforeONEleasedphysicalcycle. Runnerpreparation alone is notHWadmission.

### 2026-10-27: independent trial replay and missing receipt repair, offline

Review found per-destination ACKtime/owner and native returncode absent from
archive. Backend/transport now durably save acks.json andreceiver-returncodes.json
alongside native lines and shared captures. No earlierphysicalresults rewritten.
replay_kd09_cycle_trial.py independently reconstructs3strictnative transcripts,
final-beforeACK timing, deadline/owner, generatorper-sourcekernelruntime, rawKD09/
allNICdeltas and2.4Mconservation. MissingACK/returncodes cannotPASS. Trialreview
explicitly requires separatefixture/sourceproof/cleanup review beforewholePASS.
30cycle-suite tests PASS including positivecycle made from EXPLICITLYEDITED
single-source rawbytes/syntheticNIC/native/generator, early/missingACK rejection.
No synthetic cycle promoted to physicalevidence. Evidence
`evidence/kd09-cycle-replay-offline-v1-2026-10-27`.
NextsafeOFFLINE wholearchive reviewer for3sourceproofraw/calibration/20squiet/
V2catalogrestore/finalXDP/NIC/lease release, then finalfreeze/context qualification.
No HW accessed/newcyclicHWadmission; finaldeploymentnotyetfrozen thischeckpoint.

### 2026-10-27: whole cycle reviewer and final frozen deployment

Independent whole reviewer audit_kd09_cycle.py composes trialnative/ACK/rawNIC/
3sourcekernelruntime/2.4Mconservation with archived3sourceproofs/calibrations,
20squiet,12reverseundos/2V2catalogrestorechecks, finalXDP/process/NIC and mandatory
lease release for wholePASS. replay_kd09_cycle_proofs.py uses archived originalage
and filepins, no currentstationNIC/currentwallclock lookup. Prior single/quiet
archives cannot becomecyclePASS; missing3proofs rejected.32cycle-suite testsPASS
plus frozenhash/dryrun/overwrite/wronghost/lease refusals. Native/FPGA unchanged.
Manifest `evidence/kd09-cycle-deployment-v1-2026-10-27/bundle.json`.
Qualification `evidence/kd09-cycle-final-qualification-v1-2026-10-27`.
No physicalcyclic result yet; fullpositive wholearchive review awaits firstactual
cycle evidence (trialpositive currently explicitlysynthetic). NextapprovedONE
leasedphysicalcycle:800k/source1514B80kpps nominal10s/2.4Mtotal+6000calproof,
3proofs<=5min/35sRX/<=1sskew/6ssharedfinal/9sACK/V2quietrestore. Failclosed if
budgets unavailable; preservefailure/noautomaticretry/noFPGAwrite/reset.

### 2026-10-27: ONE cyclic attempt FAIL before sustained generator

3cal+3proof completed,3owned receivers started. Sharedbaseline capture has valid
rawKD09 linkmask[7,0,0], raisesLinkNotReady; cycle generatorneverstarted. No2.4M
trafficPASS.12undos/2V2restorePASS,finalclean/PCSready,allleasesreleased/reacquired.
Wholeaudit REPLAYED_FIXTURE_FAILURE; separatefailure-review rawdecoder replay
and no-generator/restorechecksPASS. Evidence kd09-cycle-hardware-v1-2026-10-27.
No FPGAwrite/reset/retry. CauseUNKNOWN; no permanentHWfaultclaim. NextsafeOFFLINE
startup/AF_XDP/linktransition and capturedhistory review, then qualify baseline
admission/settling design before any newphysicalattempt; linkguards unchanged.

### 2026-10-27: startup failure forensic replay and bounded-settling design

Full failedarchive hash replay confirms baseline masks7,0,0; each3ports has+1
link_down/+1reset_rise, increasinginactivecycles, acceptedbytecyclesdelta0.
Native deadlines skew218954616ns. Capture command began54.735072ms after latest
native inferredstart(deadline-35s) and lasted3.117040199s. These are host command
intervals, not precisely timestamped linkedges. Temporal association only;
AF_XDP/driver/PHY causalmechanismUNKNOWN. No cyclic generator started.
Evidence `evidence/kd09-cycle-startup-review-v1-2026-10-27/analysis.json`.

Separate OFFLINEdesign allows atmost4PRELOADobservationattempts while all3owners
attached, whole6scapturebudget plus13.3sgeneratorreserve must fitactualdeadline.
Only LinkNotReady eligible; no CRC/schema/counter-error retry, no slicing away
transitionpackets. Candidatebaseline needs WHOLEfreshwindowall7/cleanhistory,
allfailedcapturesretained; trialbaseline->final still zeroNEWreset/link/inactive/
overflow. No automaticgeneratorrepeat or physicaladmission. Design/testrequirements
in baseline-settling-design.json. NextsafeOFFLINE boundedsettlingmodel+failure
qualificationbeforeconsideringnewversioneddeployment. PriorhardwareFAILunchanged.

### 2026-10-27: bounded pre-load settling model, offline

kd09_cycle_settling.py allows max4wholewindowcapture attempts with durableevent
callback, allowners/cancellation checks and full6scapture+13.3sgeneratorreserve
admitted BEFOREeachattempt. Only LinkNotReady allows nextobservation; failed
capture timeoverrun is fatal too. CRC/schema/qualifiererror/ownerloss/cancel/
insufficientbudget never retries. Full-window stablequalification mandatory;
no transition-tail slicing. No generator execution in model.
4testsPASS:2failedthenstable/allfailedpreserved,4attemptcap,CRC/transition/slow
fatal,owner/cancel/budget prevents capture. Evidence
`evidence/kd09-cycle-settling-model-v1-2026-10-27`.
ModelNOTwired to oldfrozen/liveadapter; physicalFAILunchanged/noHWretry. Nextsafe
OFFLINE actualraw-windowqualifier/replay(captured7,0,0mustreject) and archive/durable
callbackcoupling/unknowncleanup propagation beforeversioneddeploymentreview.

### 2026-10-27: whole raw baseline qualifier, offline

kd09_cycle_baseline_window.py replays completeKD09CRC/schema/freshness/counter
window before classifyingLinkNotReady. No masks rewritten/no tail sliced. TXoverflow
change, RXerror/decreasedcounters fatal beforelinkclassification. All-UP candidate
also passes existinghealthyprovider and zeroNEWlink/reset/inactive history check.
4testsPASS:actualfailed7,0,0=>LinkNotReady;actualrestoredreadywindowPASS;
corruptCRCfatal;EXPLICITsyntheticmask7 cannothideactualreset/inactivehistory.
InitialoldhealthyproviderrejectsDOWNgenerically beforeclassification; attempt1
retained. Newrawclassificationordering separatesexistinghealthyguard, unchanged.
Evidence `evidence/kd09-cycle-window-qualification-v1-2026-10-27`.
NoHW/livewiring/newadmission. NextsafeOFFLINE versionedsettlingcapture/archive
callback andfullV2cleanupcoupling, thenreviewer/deploymentqualification; original
physicalFAIL unchanged/noautomaticphysicalretry.

### 2026-10-27: versioned settling station/backend and V2 coupling, offline

SettlingStationIO uses complete raw qualifier for PRELOADbaseline only; final
trafficcapture stays strict oldpath. Eachrawattempt gets unique existingcollector
filename beforeclassification. SettlingBackend durably records intents/rejections/
admittedindex and acceptedbaseline, using4attempt/commondeadline model. Oldfrozen
package/backend untouched; new classes notyetwired to a newliveStage/runner.
9tests PASS:realarchivedbadthenreadywindows preserved,4badwindows nobaseline,
actualinjectedcycleexecutor+realV2journal/syntheticclock/I/O with settlingpositive,
exhaustion nogenerator/full12undo,unknownchildcleanupretainsevenrestorePASS.
Archivedbad/ready are testinputs, NOTphysicalsettling/recoverytiming evidence.
Attempt1 syntheticgeneratorabsoluteend ignored addedbaselineelapsed; realruntime
gate rejected it. Fixedmodelrelative11scommandonly, failedlogretained.
Evidence `evidence/kd09-cycle-settling-backend-v1-2026-10-27`.
NextsafeOFFLINE versionedStage/runner/reviewer must bind newStationIO/backend,
revieweveryfailedrawattempt+selectedbaseline andtiming; thenfreezequalification.
NoHW/retry/newphysicaladmission; originalcycleFAIL unchanged.

### 2026-10-27: separate settling Stage/runner and attempt replay, offline

New SettlingCycleStage binds SettlingStationIO/SettlingBackend; separate runner
and preparer preserveoldfrozenpackage and label bounded-preload-settling-v2/max4.
Independent replay_kd09_cycle_settling.py reviews each complete rawattempt,
intent/resultorder/duration,6s+13.3sreserve,selectedlastpacket and exactarchivecount.
Stablecannotprecedeotherattempts; DOWNcannotbe relabelled; no missing/extraattempt.
12targetedtestsPASS including3cal/proofbinding,actualarchivedbad+readyreplay,
tamperedstablelabel/lateattemptreject, V2positive/exhaust/unknowncleanup. Tests
remain syntheticclock/callback composition, not physicalsettlingperformance.
Evidence `evidence/kd09-cycle-settling-wiring-v1-2026-10-27`.
NoHW/retry/newphysicaladmission. NextsafeOFFLINE bindattemptreview intowholeaudit,
qualify versioneddeployment/context/hashgates andfinalfreeze. PriorcycleFAIL
and oldtrialzeronewlink/reset/overflowguards unchanged.

### 2026-10-27: bounded-settling whole reviewer/final deployment frozen

Separate audit_kd09_cycle_settling.py requires every rawbaselineattempt/event,
selectedstablebaseline/deadlinereserve plus unchangedwholecycle/nativeACK/
sourceproof/runtime/conservation/quiet/V2restore/finalcleanup/leaseschecks.
PriorcycleFAIL and single-sourcePASS cannot become newcyclePASS.50offlinecycle
suite tests PASS plus bothlegacy/versioneddeploymenthash/dryrun/overwrite/
wronghost/lease refusals. No wholepositive physicalsettling claim yet.
Manifest `evidence/kd09-cycle-settling-deployment-v1-2026-10-27/bundle.json`.
Qualification `evidence/kd09-cycle-settling-final-qualification-v1-2026-10-27`.
NextapprovedONEversionedleasedcycleattempt:3freshcal/proofs,<=4preloadwholewindow
observations ONLYLinkNotReady/6sbudget+13.3sreserve,all3owners,one2.4Mgenerator,
trialzeroNEWlink/reset/inactive/overflow,9sACK/V2restore. Not an unchangedretry;
oldFAIL retained. Anypersistentdown/CRC/counter/owner/deadlinefault failsclosed;
noFPGAwrite/reset/automaticrepeat. No HW accessed thischeckpoint.

### 2026-10-27: ONE bounded-settling physical FAIL after first ACK

Baselineattempt0DOWN retained/attempt1whole stable admitted. ONEcycle2.4Mgenerator,
rawRX800kEACH,TXoverflow0/noNEWlinkresetinactive; kernel10.000115/.000126/.000211s.
All3FINISHED,finalcaptureattached. FirstprivateACK enp21s0 caused expectednative
XDPdetach; unconditionalALLownercheck before nextACK then raisedidentitychanged.
acks.json+command289emptyXDP corroborate order. Remainingnative sequences/results
notcollected;NOlosslessPASS/wholeFAIL preserved. This is ACK lifecycle software
logic conflict, not evidence of failedphysicallink duringtraffic.12undo/2V2restore/
finalclean/PCSready/leasesreleased/reacquirePASS. NoFPGAwrite/reset/retry.
Evidence kd09-cycle-settling-hardware-v1-2026-10-27. NextsafeOFFLINE trackACKed
owners independently, permitonlyconfirmednormaldetach while enforcing pending
owners/ifindices/deadlines; qualifynegativecases+replaybeforefuturedeployment.

### 2026-10-27: ACK-phase owner state repair, offline

Executor tracks locallyacknowledged set only AFTERsuccessfulprivateACK. Backend
ack_owners keeps strict ifindex/owner requirement for pendingreceivers;ACKed ones
may have sameowner or noXDP, never foreignprogram/interfacechange. Beforefinal
capture allowners still strict. Per-ACK9sdeadline/native transcript checks unchanged;
normaldetach alone does not prove sequence/cleanupPASS, strictresults stillrequired.
Fullcompositionfake now immediatelydetaches eachACKedreceiver, reproducing actual
firstACKbehavior; all3ACK/results succeed. Negativependingdetach/foreignACKedowner/
ifindexchange rejected;ACKedstillattached allowed.53cycle-suite testsPASS.
Evidence `evidence/kd09-cycle-ack-fix-offline-v1-2026-10-27`.
NoHW/retry/priorFAILrewrite. NextsafeOFFLINE audit/receiptACKphasequalification+
newversioneddeploymentfreeze/contextgates beforeanynewphysicalattempt. Existing
frozen1046-filepackageunchanged; currentworkingcodefixnotdeployed.

### 2026-10-27: ACK inspection receipts/reviewer and V3 package frozen

Backend now archives everypreACK inspection (all3XDPstates,ACKedset,start/end,
validflag), includingfailedchecks. Independent replay_kd09_ack_phase.py requires
3orderedchecks/3ACKs,exactpending/ACKedstate,allifindices,own-or-emptyonlyforACKed,
inspectionbeforeACK andmonotonictimes. Pendingdetach/foreignACKedprogram/changed
history/earlyACK rejected. WholeV3audit requires this in addition to unchanged
trial/proof/settling/V2restore/cleanup review.55cycle-suite testsPASS plus separate
ACKfixeddeploymenthash/dryrun/overwrite/wronghost/lease gates. Native/FPGA unchanged.
Manifest `evidence/kd09-cycle-ack-fixed-deployment-v1-2026-10-27/bundle.json`,
ack_phase pending-versus-acknowledged-v3. Evidence kd09-cycle-ack-receipts-v1-2026-10-27.
No HW thischeckpoint; priorFAILs preserved. NextapprovedONEleasedV3physicalcycle
withsame2.4M/<=4preloadobservations/35sRX/9sACK/V2restore; inspect/replayallreceipts,
noautomaticrepeat/reset/FPGAwrite. Anyforeign/pendingdetach/time/error failsclosed.

### 2026-10-27: ONE cyclic V3 physical and whole replay PASS

3x800000unique1514B/2.4Mtotal,3nativePASS_SEQUENCES/returncodes0,0missing/
duplicate/reorder/malformed/source/CRC/PHY/nativeerrors. RawRX800kEACH/TXoverflow0/
background0/noNEWlinkresetinactive. Kernel10.000224/.000057/.000263s at requested
80kpps/source; noindependentwirepacingclaim. Baseline0LinkNotReady/1whole stable
retained/replayed;3privateACKhistory/expecteddetach/pendingstrictownersPASS.
12undo/2V2catalog/profilebytes/managementrestorePASS/exactruntimefalse,finalclean/
PCSready/allleasesreleased/reacquirePASS. NoFPGAwrite/reset/generatorrepeat.
Evidence `evidence/kd09-cycle-ack-fixed-hardware-v1-2026-10-27/README.md`.
PriorcyclicFAILs unchanged;scopeONE10s3portcyclic1514B/CPUdisabled,notfull11/CPU/
smallframe/maxpacket-rate/independentwirelatency/unboundedsoak signoff.
NextsafeOFFLINE consolidate reproducible qualification matrix/remainingconstraints
before any newphysicalscope; no identicaltrialrepeat needed.
