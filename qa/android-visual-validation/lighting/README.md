# Authored light/normal/color/depth visual gate

One GLES DEX-only APK, x86_64 API35 emulator, KVM and requested SwiftShader; require actual backend, depth attachment >=16 bits, exact ADB stage order and same process per repetition. Two repetitions of A/B/A, only runtime light intensity 0/1/0 changes in target. Eight 2x2 panels:
1. Target light on/off over four asymmetric RGB-encoded authored normal texels.
2. Invariant matching light-on normal reference.
3. Opposite light direction.
4. Flat normal texture.
5. Code-space RGB multiplied by 0.5.
6. Explicit piecewise sRGB decode, linear multiplication and encode in shader.
7. Real GLES depth test: near quad first, far quad last; near survives.
8. Depth disabled: same draw order, far overwrites.
Independent CPU oracle including normalized normal vectors and explicit sRGB equations, 32 GL samples + 32x49 ADB ROI samples per frame. Exactly first two regions change substantially; remaining controls stable, target B matches reference, rollback/relaunch parity. Existing known-system-dialog acknowledgment reused. Source-free oracle controls before boot.

This is not an sRGB texture import/attachment or Android display color management test, not DXT5nm/tangent-space conversion, not actual shadow maps, PBR, original lighting, or a RAFT restoration. Real depth visibility is tested, but depth occlusion is not cast shadows. No Vulkan rendering, ARM64 or phone claim. No original game input. Once measured, close the bounded authored baseline; prioritize any authorized and runnable source-consistent repair candidate rather than indefinitely expanding synthetic scenes. A separate shadow map or Android Vulkan presentation test can be justified if needed by such a candidate; never block the other branches.

## Verified result
[46509870618 receipt](../receipts/lighting-46509870618.json): actual depth 24 bits, 192/192 GL and 9408/9408 screenshot ROI exact, 12800 changed full-image pixels per repeat, exact full-image rollback/relaunch. Authored-only.
