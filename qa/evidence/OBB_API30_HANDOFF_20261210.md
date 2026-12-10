# API30 OBB transport handoff — 10 December 2026

## Verified boundary

- [Actual shell preflight failure #48497862230](obb-post-push/actual-48497862230.json): four permission-denied directory observations after package installation; no capacity result or push.
- [Actual app-owned small witness #48499544084](actual-obb-owner-48499544084.json): 4096 exact bytes written/read by the owning app; StatFs available 6022799360 bytes; ordinary shell read denied.
- [Actual full-length app-owned delivery #48500897566](actual-obb-owned-transfer-48500897566.json): all seven job steps and 25 command phases succeeded, exact 2328136268 authored bytes, host stream and app independent persisted full SHA-256 match, stable PID, cleanup. The same authored loopback sender/receiver was tested on API30 x86_64 with requested lavapipe, not original Unity or ARM64 process execution.

## Conditional recommendation to the original-player owner

Wait for the immutable currently running original build and guest evidence, do not cancel or rerun it solely because the fixture shell failed. If the original guest reaches the same OBB boundary, consider a separately reviewed diagnostic-only app-owned installer phase in the original package UID, before normal Unity startup. Preserve all original build, Component annotation, package-signature, API/ABI and runtime gates. Keep original OBB path/version and authenticated APK/OBB pair exact. Do not use a different companion package to write another app's directory. No privilege escalation, storage bypass, weakening the package signature, arbitrary file or network interface, original data publication or production change.

The authored Java receiver and host streamer under `qa/evidence/obb-owned-transfer/` are fixture-only and MUST NOT be copied unchanged: hardcoded generated payload size/digest, synthetic package/version, fixed loopback HTTP and authored pattern. An original diagnostic would need its own separately pinned, authorized same-run package/version/digest/length and exact private source file, bounded loopback transport only, and a normal app-owned prelaunch component. Require full host rehash, verified application-owned temporary file, fsync, atomic same-directory commit with no overwriting pre-existing files, independent persisted reread, and no launch until the receipt passes. Fix fixture ownership weakness before adaptation: its finally block deletes a pre-existing .part if createNewFile rejects; track creation ownership explicitly. Its exists()+renameTo check is not atomic no-replace under concurrent writers. Positive isolated run does not exercise those failures. Use fresh exclusive destination and separately validated no-overwrite semantics. Avoid a publicly accessible arbitrary downloader and leave normal launch/UI behavior unchanged; remove test-specific endpoint and temporary data after transfer. A cooperating diagnostic build must be reviewed by its owner before any original assets are involved.

Rejoin actual Unity OBB open, actual Vulkan lifecycle, menu readiness and target scene/draw/pixels independently. Byte match alone proves none of those. Do not treat app-side streaming as adb push success or change production API/backend. No XAPK or phone delivery.

Current original run at observation: #48492864408 job 148967812268, in_progress, 25 successful steps; active 26. No intervention or original branch edits.
