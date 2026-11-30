# Authored water/FFT/foam visual bridge

Fire34 synthetic measurement passed [46504440884](https://github.com/alwansan/raf/actions/runs/46504440884). No qualified original water or fire production candidate is implied. Existing numerical Vulkan tests in the independent emulator branch already proved a 4x4 FFT and sample/raster/blend paths (e.g. [46236792356](https://github.com/alwansan/raf/actions/runs/46236792356), [46236792463](https://github.com/alwansan/raf/actions/runs/46236792463)). This test extends the inherited, authored code with actual on-guest RG32F normal and one-sentinel readback and an independent screenshot gate, without modifying that branch or the GT branch.

Same x86_64 Android API35 AVD/SwiftShader for two separate executables: native Vulkan compute probe launched by ADB and DEX-only GLES Activity. The temporary instrumented C copy exports its actual mapped RG32F normal and missing-texel output only after numerical checks; bridge validates these values against the separate CPU reference then encodes RGBA8 (R,G=2*value+128, sentinel -> 0,0). APK receives both payloads via exact ADB extras and logs them. This is a **CPU-mediated diagnostic transfer, not Vulkan-to-GLES GPU interop or Vulkan presentation**. No game source or assets. Native ARM64 not tested.

Top half: 4x4 water-only color cells. Bottom: same texels plus straight alpha foam overlay. A=normal, B=one skipped FFT write at (2,1), A=rollback, repeated after app relaunch. Sentinel affects exactly cell 6 and 22; all other regions invariant; foam positive in normal, disappears for sentinel. 32 GL samples and 32x49 ADB ROI samples per frame, independent expected RGB, same-APK PID within each repeat. Same tolerances as Fire34. This is a diagnostic visualization, not actual ocean simulation, IFFT, foam physics, or an RAFT fix.

After outcome: record actual backend/provider, native executable and APK hashes, input hashes, raw screenshots and pixel receipt. Do not proceed to claim a game repair without authorized source-consistent candidate.

## Verified result
[46506345324 receipt](receipts/46506345324.json): Vulkan RG32F/RG16F numerical PASS, RG32F bridge to GLES visual PASS, all 192 GL and 9408 screenshot ROI samples within tolerance (max channel error 1), exact rollback, only cells 6 and 22 changed. Authored-only; no game restoration.
