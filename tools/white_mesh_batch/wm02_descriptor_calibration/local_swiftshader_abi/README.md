# WM02 local authored loader test only: reduced Vulkan ABI declarations

Do not install these headers, use them for the Android/production build, or substitute them into the exact Lavapipe canary. They are an intentionally incomplete Linux x86_64 declaration subset, for the pinned local observer test only. The normal SDK remains required elsewhere.

## Upstream copyright and license

- Core declarations: Copyright 2015-2024 The Khronos Group Inc.
- Loader declarations: Copyright 2015-2023 The Khronos Group Inc.; Copyright 2015-2023 Valve Corporation; Copyright 2015-2023 LunarG, Inc.
- SPDX-License-Identifier: Apache-2.0. See the adjacent complete Apache License 2.0 text.

Upstream [Vulkan-Headers v1.3.290](https://github.com/KhronosGroup/Vulkan-Headers/tree/v1.3.290). Derived from [vulkan_core.h](https://github.com/KhronosGroup/Vulkan-Headers/blob/v1.3.290/include/vulkan/vulkan_core.h) (Git blob 62b079c83bb1dc59092cf55287c5f08a7df80ffd), [vk_layer.h](https://github.com/KhronosGroup/Vulkan-Headers/blob/v1.3.290/include/vulkan/vk_layer.h) (19d88fce4bac25a66ced1cb79a909dd702d2ab88). The latter has its original copyright/license notice preserved.

## Modifications (2026-12-12)

Core: selected the exact observer's referenced typedefs, function-pointer declarations, necessary transitive types, complete structs whose fields are accessed, fixed array-bound definitions and required enum values with max-enum sentinels. Unused pointed-to structs are forward declared; enums intentionally omit unrelated values. Added a Linux x86_64-only preamble with pointer handles and empty platform calling convention; no general SDK, extension, cross-platform or ABI-conformance claim. Layer: retained the exact upstream prefix through VkLayerDeviceCreateInfo, removing unused later chain interfaces. vulkan.h is a local include-only wrapper. This is a test dependency copy, not a change to the actual authored observer.

The wrapper authenticates exact local Git blobs before compiling the unmodified observer and generated tracker. The extracted files match the bytes used in the actual local run:
- vulkan_core.h: 26613 bytes; Git blob c9fb72974036c98525981a5b764f9bae05b9ce1c; SHA256 ba16327f7c32e3c462b4bf3c85dfb3c45fb4f1c3002037fe08e6be8345378966.
- vk_layer.h: 4943 bytes; Git blob cda4be985b413d55364cccc5684a8eeecc529da4; SHA256 3dc357751a6bd24b08fb5e093e36b4d4ad3f75844c87626688595df6c419ba61.

To reproduce on the exact pinned Chromium SwiftShader/Khronos local environment:

```sh
cd tools/white_mesh_batch/wm02_descriptor_calibration
for mode in off on shifted excluded; do
  python local_swiftshader_loader_observer.py "$mode" --root . --include local_swiftshader_abi/include --base local_swiftshader_indexed_probe.py --barrier local_swiftshader_validation_barrier.py
done
```

No original game data, Android, Lavapipe or production admission follows.
