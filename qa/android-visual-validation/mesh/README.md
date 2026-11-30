# Authored indexed mesh, material, UV, tint and ground visual gate

Fire34 and water/FFT/foam have separate synthetic PASS receipts. This next fixture does not consume RAFT game inputs, shaders, meshes, textures or materials. No original repair candidate is inferred. A single DEX-only APK runs on API35 x86_64 with actual GLES draw/readback and ADB screenshots; SwiftShader requested, actual renderer/ABI logged. No Vulkan/native ARM64/translated ARM64/phone claim.

Eight panels arranged in two columns and four rows:
1. Target: A binds white 1x1 texture, B binds authored asymmetric 2x2 object texture, A restores white. The same VBO/EBO, UVs, shader, geometry and material tint stay fixed.
2. Invariant object reference with the same normal UVs.
3. Invariant U-reversed object.
4. Invariant V-reversed object.
5. Invariant object tint (0.5,1,0.25).
6. Invariant white texture with nonwhite tint (0.25,0.5,0.75).
7. Invariant independent ground texture with UV span 2x2 and repeat.
8. Invariant single-repeat ground comparator.

Actual GLES interleaved float32 XY/UV vertex buffer and uint16 element buffer, 32 vertices and 48 indices; all eight draws indexed, one shader, nearest texture sampling. Hash the authored VBO/EBO upload inputs and three RGBA8 texture payloads; check exact hashes against an independently generated Python oracle. Hashes authenticate the bytes passed to the API, not GPU memory readback. Shader samples actual bound textures and multiplies tint. No shader override of the target output. A/B/A twice via ordinary ADB taps, same APK and process per repeat. 128 GL RGBA + 128 x49 ADB ROI samples each frame, 768 GL and 37632 screenshot samples total. Exactly first 16 regions must change in B, all other panels invariant, rollback/relaunch parity, B equal to reference. Independent UV/tint/repeat controls and expected RGB; tolerances 4 GL, 8 screenshot, 2 rollback. Source-free oracle controls run before boot. Reuse the existing system-dialog handler (accessibility preferred); failure does not relax gates.

This diagnoses the capacity to see texture-binding/UV/tint/repeat differences in an authored indexed mesh, not the root cause of RAFT white meshes, original importer or serialized mesh parity, PBR, linear/sRGB, lighting, shadows, actual terrain, or an original restoration. After results, decide whether to separately measure color-space/normal/depth/lighting with bounded authored controls.
