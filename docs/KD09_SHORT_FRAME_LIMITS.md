# Short-frame limits review — 2026-10-28

The successful KD09 cycle used1514-byte frames and requested80kpps/source.
At60bytes withoutFCS,80kpps occupies53.76Mb/s includingFCS/preamble/IFG;
1Gbps minimumframe limit is1000000000/(84*8)=1488095.238pps. Thus a60B80k
trial would establish finite short-frame behavior, not maximum packet-rate proof.

Existingordinarynative receiver supports60/512/1514B but limitscount100000.
Its separate800000/35s/privateACK tuple REQUIRES1514B; both CLI and sequence
initializer enforce it. Genericgenerator accepts100000/60/80000 but rejects
800000/60. No limits changed in thisreview.10s atminimum-frame line rate would
need approximately14.88millionframes/source, outside allcurrentclosednativeprofiles.

Historical CPU assignment/ring4096/batchedreceiver evidence contains hostloss;
these are dated otherimages/harnesses, not proof of a KD09fault. Ringchanges also
historically caused linkreadiness rejection. NoCPUaffinity/ringtuning proposed.
See [machine-readable review](../evidence/kd09-short-frame-limits-v1-2026-10-28/review.json)
for exacthistoricalstatuses and source/evidenceSHA256.

Next safe offline candidate:10000060B@requested80000pps nominal1.25s,one source,
ordinarypinnednative/V2restore,three-source proofs onlyiflatercyclicscopequalified.
Needs its own closedplan/transcript/accounting/replay and deployment qualification.
No new physical admission; minimum-frame line rate/longduration remain open.
Reproduce: `python3 scripts/review_kd09_short_frames.py` (no device access).

## 2026-10-28 closed finite60B contract, offline

`kd09-single-60b-100k-80k` normalizes only100000/60B/80000pps nominal1.25s,
20sordinarynativeRX/10snativeACK/9ssoftwareguard;8.55sminimumremainingreceive.
Existing1514B and800k specialprofiles unchanged. Four tests PASS:actualsingle
executor with syntheticrawKD09/native transcript100k/6Mbytes, exactadmission
boundary, undersizedbytecount/duplicate/crash/late/reset/foreignowner rejection,
actualkernel1250000us andwrongframesize rejection. Four legacycontract testsPASS.
No nativebinarychange/livebackend/deployment/physicaladmission yet.
Evidence `evidence/kd09-short-contract-v1-2026-10-28`.
NextsafeOFFLINE prerequisite-pinned60Bbackend+V2stage/reviewerqualification,then
frozendeployment beforeONEfinitephysicalattempt;notfullminframewire-rateclaim.

## 2026-10-28 pinned short backend/V2/reviewer coupling

ShortBackend/ShortStage require pinnedsuccessfulcyclicV3audit andeveryrawfile,
closed100k60B80kpps plan, unchangednative8587pin. Calibration/sourceproof still
1000x60B each and outside trialbaseline. Fullstage syntheticI/O runs actualsingle
executor with6Mbyte accounting. SeparateV2transaction keeps12undo/catalog/profile/
managementchecks andunknownchildleaseretention. Independentshortreviewer normalizes
60B profile and rejects historical1514Btrial as60Bqualification.
14testsPASS:contract,fullcal/proof/executor,queue/proof/native failures,V2rollback/
unknowncleanup,actualpinnedcyclicprerequisite/changedpin/wrongplanbeforeIO,
old1514archive cannotbecome60BPASS. Evidence kd09-short-coupling-v1-2026-10-28.
NoHW/nativechange/frozenpackage/physicaladmission. NextsafeOFFLINE short-specific
runner/deploymenthash/contextqualification thenONEboundedphysicaltrial; finite
1.25s/53.76Mb/s theoreticaloccupancy,notminframepacket-ratequalification.

## 2026-10-28 finite60B runner/deployment frozen

Short-specificroot/canonicallease/host/USB/NIC/hash/readinessrunner wires
ShortStage/ProfiledCollector/V2transaction.14offline tests plus frozenfilepins,
dryrun/overwrite/wronghost/lease refusalsPASS. Manifest
`evidence/kd09-short-deployment-v1-2026-10-28/bundle.json` (1257files).
Qualification `evidence/kd09-short-final-qualification-v1-2026-10-28`.
NextapprovedONEleasedfinite100k60B80kpps nominal1.25s,20sRX/9sACK,
1000cal+1000proof/20squiet/V2restore; independentraw/byte/sequence/NICreplay after.
NoHWaccess in thischeckpoint. NoFPGAwrite/reset/automaticgeneratorrepeat or
minimumframewire-rateclaim; unknowncleanupretainsleases.

## 2026-10-28 ONEfinite60B physical and independent whole replay PASS

100000unique/6000000bytes,zero sequence/native/NIC/CRC/PHYerrors,rawRX[0,0,100000],
TXoverflow0/background0/noNEWlink/reset/inactive. Kernel1.250059s at requested80kpps.
12undo/2V2catalog/profilebytes/managementrestorePASS/exactruntimefalse;finalclean,
PCSready/allleasesreleased/localreacquirePASS. NoFPGAwrite/reset/repeat.
Evidence `evidence/kd09-short-hardware-v1-2026-10-28/README.md`.
Finite1.25s single-source60Bonly,notminframewire-rate or cyclicshortframeproof.
NextsafeOFFLINE matrixupdate/512Bfiniteprofilegapreview beforeanynewphysicalscope.
