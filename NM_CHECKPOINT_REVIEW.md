# NetworkManager checkpoint review

Offline review, 2026-10-22. No checkpoint created or hardware accessed.

Pinned upstream source: [nm-checkpoint.c at 2fbaca1cbc72](https://github.com/NetworkManager/NetworkManager/blob/2fbaca1cbc7237175f91445e9d58cab775218f5c/src/core/nm-checkpoint.c).
SHA256: `ce7c2ed4d689801edc956b38417ab12b6f734593f8766774450e4cf5d30b2b60`. This is upstream code, **not a match to the installed EKF package**.

The checkpoint records device state, connection and explicit/permanent management information. Its initially disconnected branch requests deactivation of an active connection. Device autoconnect policy is absent from the checkpoint record. Thus exact restoration of our runtime policy is not established. Rollback results alone cannot replace independent settled-state comparison. Active-profile restoration may update or recreate settings, another reason to retain profile hashes.

[Official D-Bus API](https://networkmanager.dev/docs/api/latest/gdbus-org.freedesktop.NetworkManager.html#org.freedesktop.NetworkManager.CheckpointCreate) provides explicit device lists, automatic timeout and per-device rollback results. Empty device lists cover all devices; they are prohibited for this shared host. No zero timeout or operation affecting someone else's checkpoint is acceptable here.

Decision: do not add checkpoint calls to the live controller yet. The existing conservative admission stays in force. A checkpoint cannot be assumed to cover sysctl, queue configuration, packet-generator or XDP resources.

Next bounded read-only inventory under all three leases: obtain installed NM package/version, supported D-Bus checkpoint methods, existing checkpoint list and exact device paths/PCI/MAC mapping. No checkpoint create/destroy/rollback in that inventory. Audit matching distribution source, especially device autoconnect blocking and asynchronous deactivation, before implementing a test-only lifecycle.

Any future candidate must use exactly three verified dedicated device paths, finite timeout, no destructive/global flags, ownership recorded before mutations, per-device result checks, and the unchanged independent final comparison. These are proposed implementation constraints; no physical checkpoint restoration is qualified.


## Installed package matched — 2026-10-22

Read-only EKF inventory under all three leases: NetworkManager1.54.3,
Ubuntu package/source1.54.3-2ubuntu3.1; checkpoint methods present, no existing
checkpoints (`ao 0`). Management192.168.2.12 UP; leases released. No checkpoint,
NIC policy or FPGA changes. Raw inventory: evidence/nm-checkpoint-inventory-2026-10-22.json.

[Ubuntu source package](https://packages.ubuntu.com/source/resolute-updates/network-manager)
archives were downloaded from archive.ubuntu.com and verified against the DSC
SHA256/size entries. This verifies archive integrity against that descriptor;
DSC signature validation and installed binary reproducibility were not performed.
Distribution patches do not target nm-checkpoint.c or nm-device.c. Original
checkpoint file matches the upstream1.54.3 tag byte-for-byte. Archive/file hashes
and patch inventory are in evidence/nm-1.54.3-source-audit.json.

In matching source, setting device Autoconnect=true clears ALL autoconnect-block
flags; false sets the USER flag. Disconnect's MANUAL_DISCONNECT flag is separate.
Checkpoint DeviceCheckpoint has no corresponding saved field. This supports a
specific limitation: restoring the public boolean does not reconstruct hidden
activation history. Initially disconnected checkpoint rollback requests a state
transition, not the explicit Disconnect operation's manual block. These are source
findings, not an observed checkpoint test. Source locations: nm-device.c19486–19491,
14852–14856; nm-checkpoint.cDeviceCheckpoint and initially-disconnected branch.

Decision: checkpoint alone is not an established cure. Do not add checkpoint
mutations or repeated admission retries. Keep all earlier exact-conservation and
restoration failures. Next offline design an additional non-quiescing tagged-test
mode: exact test-sequence RX proof, explicit foreign/background accounting and
separate FPGA error counters; no exact total-ingress conservation claim when
background is present. This would be a distinct evidence scope, not reinterpretation
of previous FAILs; existing strict test and comparator remain available unchanged.
