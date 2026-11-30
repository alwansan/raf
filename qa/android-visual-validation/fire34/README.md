# Fire34 authored GLES measurement (not a RAFT fix)

Candidate gate: GT [46500140577](https://github.com/alwansan/raf/actions/runs/46500140577), head 114ec729e640c70335832d2f2a6db4e1977c29cd, proved exact uniform lanes but dynamic candidates retained zero alpha in isolated Unity. Literal substitution is diagnostic only. No admitted runnable candidate or authorized game input is established by that evidence. This fixture is independently authored and does not consume any game source, shader, material, texture or scene.

One DEX-only APK, one x86_64 API 35 AVD, KVM, requested SwiftShader. Actual GLES renderer/vendor/version, draw and readback required. No Vulkan execution claim, no native ARM64 APK/guest or translated process claim, no device claim. App process architecture/bitness and package native ABI metadata are recorded separately. Ephemeral signing key is not uploaded. No production APK or XAPK.

## Run 46502528819: readback PASS / screenshot FAIL

[Safe receipt](receipts/46502528819.json). The six raw screenshots included Android's ordinary **Viewing full screen** education dialog: target regions obscured and other sampled regions dimmed to half their expected RGB. All 48 GL RGBA samples matched exactly. The full screenshot gate failed (2352/2352 ROI samples mismatched). Before stage A on each relaunch, use normal ADB UI acknowledgment of the identified system dialog: exact system-owned accessibility title/button, or the inspected 320x640 overlay/button/dimmed-control signature. Record the method and before/after screenshots when a tap is required; reject unexpected fixture-stage changes. No system setting override, no tolerance or shader change. A subsequent run must still pass all original GL and screenshot assertions.

## Measurement
Rows (top to bottom): target, invariant positive control, invariant negative control, bare background. Each has dark and light backgrounds. Target A has alpha 0 (invisible), B alpha 0.5, rollback A alpha 0. Source RGB (224,96,32); backgrounds (32,64,96) and (160,192,224). Straight-alpha blend expected RGB at B is (128,80,64) and (192,144,128). Positive and negative controls do not change. No animation, game effects or actual Fire34 shader. Only the synthetic target uniform changes, via ADB taps; same process within each A/B/A. Repeat after force-stop/relaunch, same emulator and APK. Eight GL RGBA samples and 8 x 49 screenshot ROI RGB samples each frame. Tolerances: GL 4, screenshot 8, rollback and invariant controls 2 channel levels. GL surface alpha maintained opaque. No full-frame equality claim.

Workflow: [android-visual-fire34.yml](../../../.github/workflows/android-visual-fire34.yml), isolated push trigger and workflow_dispatch. Artifacts include synthetic screenshots, pixel checks, filtered fixture logs, ADB and build provenance, APK hash and safe fixture APK; never a signing key. A failure/queued run is not a PASS. Evidence retention 7 days; record run and exact source head after observing conclusion.

Next if measured: synthetic FFT/Foam with known small reference transform, separate compute/readback vs visible water/foam compositing, and explicit actual backend; then mesh/UV/texture/tint/ground controls. These measure the harness, not restore game assets or close GT gates.

## Verified follow-up
[Run 46504440884 receipt](receipts/46504440884.json): all 48 GL samples and all 2352 screenshot ROI pixels exact; ordinary accessibility acknowledgment worked. Authored GLES measurement PASS only.
