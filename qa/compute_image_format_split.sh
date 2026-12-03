#!/usr/bin/env bash
set -euo pipefail
[[ "$GITHUB_REPOSITORY" == alwansan/raf && "$GITHUB_REF" == refs/heads/qa/android-emulator ]]
mkdir -p evidence
if ! command -v glslangValidator >/dev/null || ! command -v spirv-val >/dev/null || ! command -v spirv-dis >/dev/null || ! command -v spirv-cross >/dev/null; then
  sudo apt-get -o APT::Update::Error-Mode=any -o Acquire::Retries=2 update
  sudo apt-get -o Acquire::Retries=2 install -y --no-install-recommends glslang-tools spirv-tools spirv-cross
fi
glslangValidator --version | tee evidence/glslang-version.txt
spirv-val --version | tee evidence/spirv-tools-version.txt
dpkg-query -W spirv-cross | tee evidence/spirv-cross-version.txt
glslangValidator -V --target-env vulkan1.0 -S comp -o evidence/split-direct.spv qa/compute_image_format_split.comp
spirv-val --target-env vulkan1.0 evidence/split-direct.spv
spirv-cross evidence/split-direct.spv --hlsl --shader-model 50 --output evidence/split-generated.hlsl
glslangValidator -D -V --target-env vulkan1.0 -S comp -e main -o evidence/split-raw.spv evidence/split-generated.hlsl
spirv-val --target-env vulkan1.0 evidence/split-raw.spv
spirv-dis --raw-id evidence/split-raw.spv -o evidence/split-raw.spvasm
python3 -B qa/compute_image_format_split.py evidence
spirv-val --target-env vulkan1.0 evidence/split-candidate.spv
# Naive wrong contract can be structurally valid but is never dispatched.
spirv-val --target-env vulkan1.0 evidence/split-naive.spv
for module in evidence/*.spv; do
  spirv-dis --raw-id "$module" -o "$module.spvasm"
done
sha256sum qa/compute_image_format_split.{comp,py,sh} evidence/*.spv evidence/split-receipt.json | tee evidence/split-sha256.txt
echo 'SPLIT_JOB_PASS guest=false admission=false'
