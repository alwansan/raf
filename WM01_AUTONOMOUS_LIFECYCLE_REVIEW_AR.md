# WM01 — حدود أدلة دورة الحياة والملفات الداخلية (4 ديسمبر 2026)

Reviewed producer commit [d14074988a2c](https://github.com/alwansan/raf/commit/d14074988a2c70919e488fcae3ad9f948c99eb0d), in particular `wm01_runtime_boot.sh`, `wm01_guest_exit_diag.py`, `Wm01AndroidNativeRuntime.cs`, and the source-free builder. The autonomous embedded input removes the host's external-storage ready/push dependency. App-owned internal awake and first-frame files commit to the exact embedded input SHA; a same-run Vulkan compute receipt remains mandatory. This is a better discriminator, not actual game proof. AndroidJNI is now explicitly declared for the authored player. No private paths/logs/assets were acquired.

## Independent local source review controls

Executed the copied `classify_lifecycle` function from the pinned producer revision in Python with five authored assertions/fixtures (no actual guest data):

1. Four disjoint snapshots, each providing only one of resumed activity, target window, associated surface, and awake display: the combined streams produce all four true, but no individual tuple has all true.
2. Background layer named `Background for SurfaceView[<target>/.UnityPlayerActivity]` sets target_surface_observed.
3. Animation leash named `Surface(name=<target>/.UnityPlayerActivity)/@0x42 - animation-leash` sets target_surface_observed.
4. Neighboring package with suffix .other does not match the target surface.
5. A positive tuple of resumed/focused/associated-surface/awake strings is recognized.

Five controls passed. The first three establish **interpretation limits**, not evidence of actual false attribution. Current flags explicitly say "observed"; snapshots are appended separately and are not a synchronized sample. A SurfaceFlinger layer name, including background or transition layers, does not prove a rendered Unity frame. The last two are positive and negative classification controls.

## Next interpretation and recommendation

- Retain the current test and await its genuine terminal evidence; don't repeat the running probe. Treat aggregate flags as independent existential observations. If localization needs co-occurrence, preserve private snapshot sequence numbers and bounded per-command success/timing; publish only counts of matched complete tuples. Even sequential dumps are not atomic.
- Distinguish managed Awake and first-frame coroutine continuation from actual presentation. Neither a focus flag nor a named layer nor a first-frame file proves a visible frame. Require the exact compute receipt separately, and for visual claims use the already-established lab screenshot/pixel oracle with an authored changing scene.
- If internal receipt remains missing, separate exact APK ELF/signature/installed identity, run-as admission, Android Activity lifecycle, a before-scene managed runtime hook, and private internal marker verification. Don't infer that external storage caused the prior failure just because this test changes both storage and initiation. Do not weaken the original integrated material or compute gates.
- No actual new failure cause inferred. No producer changes, original Android candidate, native ARM64, production or XAPK.
