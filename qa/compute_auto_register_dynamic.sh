#!/usr/bin/env bash
set -euo pipefail
[[ "$GITHUB_REPOSITORY" == alwansan/raf && "$GITHUB_REF" == refs/heads/qa/android-emulator ]]
mkdir -p evidence
phase=compile
if ! command -v glslangValidator >/dev/null || ! command -v spirv-val >/dev/null || ! command -v spirv-dis >/dev/null || ! command -v spirv-cross >/dev/null; then
  sudo apt-get -o APT::Update::Error-Mode=any -o Acquire::Retries=2 update
  sudo apt-get -o Acquire::Retries=2 install -y --no-install-recommends glslang-tools spirv-tools spirv-cross
fi
glslangValidator --version | tee evidence/glslang-version.txt
spirv-val --version | tee evidence/spirv-tools-version.txt
cp qa/compute_register_guest_cb_dynamic.hlsl evidence/dyn-direct.hlsl
glslangValidator -D -V --target-env vulkan1.1 -S comp -e Kernel -o evidence/dyn-direct.spv evidence/dyn-direct.hlsl
spirv-val --target-env vulkan1.1 evidence/dyn-direct.spv
spirv-dis --raw-id evidence/dyn-direct.spv -o evidence/dyn-direct.spvasm
phase=roundtrip-source
dpkg-query -W spirv-cross | tee evidence/spirv-cross-version.txt
spirv-cross evidence/dyn-direct.spv --hlsl --shader-model 50 --output evidence/dyn-roundtrip-generated.hlsl
python3 -B qa/compute_register_guest_cb_dynamic.py rename evidence
phase=roundtrip-compile
glslangValidator -D -V --target-env vulkan1.1 -S comp -e Kernel -o evidence/dyn-roundtrip.spv evidence/dyn-roundtrip.hlsl
spirv-val --target-env vulkan1.1 evidence/dyn-roundtrip.spv
spirv-dis --raw-id evidence/dyn-roundtrip.spv -o evidence/dyn-roundtrip.spvasm
phase=roundtrip-structure
python3 -B qa/compute_register_guest_cb_dynamic.py structure evidence
sha256sum -c <<'SUM'
ec1c434126b79141a01ca097e8aca8ddc22c419cead334554b98307f95ceeabf  evidence/dyn-direct.spv
90db9d7438d8de0856ac715017029736a70fe39a02eceaf766e520f498942134  evidence/dyn-roundtrip.spv
SUM
python3 -B qa/compute_auto_register_dynamic.py sources evidence
glslangValidator -D -V --target-env vulkan1.1 -S comp -e Kernel --auto-map-bindings -o evidence/auto-explicit.spv evidence/dyn-roundtrip.hlsl
glslangValidator -D -V --target-env vulkan1.1 -S comp -e Kernel --auto-map-bindings -o evidence/auto-raw.spv evidence/auto-source.hlsl
spirv-val --target-env vulkan1.1 evidence/auto-explicit.spv
if spirv-val --target-env vulkan1.1 evidence/auto-raw.spv > evidence/auto-raw-validator.txt 2>&1; then
  echo "AUTO_RAW_VALIDATOR rc=0 admission=false"
else
  echo "AUTO_RAW_VALIDATOR rc=$? admission=false"
fi
spirv-dis --raw-id evidence/auto-raw.spv -o evidence/auto-raw.spvasm
python3 -B qa/compute_auto_register_dynamic.py derive evidence
spirv-val --target-env vulkan1.1 evidence/auto-normalized.spv
cmp evidence/auto-normalized.spv evidence/dyn-roundtrip.spv
sha256sum qa/compute_auto_register_dynamic.{py,sh} evidence/*.spv evidence/auto-register-receipt.json | tee evidence/auto-register-sha256.txt
