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
python3 -B qa/compute_register_guest_dual.py sources evidence
for variant in a b; do
  glslangValidator -D -V --target-env vulkan1.1 -S comp -e Kernel -o "evidence/dual-$variant.spv" "evidence/dual-$variant.hlsl"
  spirv-val --target-env vulkan1.1 "evidence/dual-$variant.spv"
  spirv-dis --raw-id "evidence/dual-$variant.spv" -o "evidence/dual-$variant.spvasm"
done
python3 -B qa/compute_register_guest_dual.py structure evidence
sha256sum -c <<'SUM'
c4f3c3e93a3be10d2a539650db4fc2b12cd776542ad4ff28c931019ee66a7ad3  evidence/dual-a.spv
73a626706a0fce2b811f007a7b4a2ef78a3a408d13a4f5424adbd8ba30acd599  evidence/dual-b.spv
SUM
phase=roundtrip-source
dpkg-query -W spirv-cross | tee evidence/spirv-cross-version.txt
for variant in a b; do
  spirv-cross "evidence/dual-$variant.spv" --hlsl --shader-model 50 --output "evidence/rt-$variant-generated.hlsl"
done
python3 -B qa/compute_register_guest_roundtrip.py rename evidence
phase=roundtrip-compile
for variant in a b; do
  glslangValidator -D -V --target-env vulkan1.1 -S comp -e Kernel -o "evidence/rt-$variant.spv" "evidence/rt-$variant.hlsl"
  spirv-val --target-env vulkan1.1 "evidence/rt-$variant.spv"
  spirv-dis --raw-id "evidence/rt-$variant.spv" -o "evidence/rt-$variant.spvasm"
done
phase=roundtrip-structure
python3 -B qa/compute_register_guest_roundtrip.py structure evidence
sha256sum -c <<'SUM'
96a199759b468d587a06bb1afb5e6321d5f340b492717969233f5f56a4430372  evidence/rt-a.spv
4085eadc8caa17bf400a0ea86eb155a2d8feedf4c2552ed525cd272b3fc3f5c4  evidence/rt-b.spv
SUM
python3 -B qa/compute_buffer_abi_gate.py evidence
python3 -B qa/compute_local_register_roundtrip.py sources evidence
for variant in a b; do
  glslangValidator -D -V --target-env vulkan1.1 -S comp -e Kernel -o "evidence/local-$variant-raw.spv" "evidence/local-$variant.hlsl"
  # Record generic validator behavior without treating it as descriptor admission.
  if spirv-val --target-env vulkan1.1 "evidence/local-$variant-raw.spv" > "evidence/local-$variant-raw-validator.txt" 2>&1; then
    echo "REG_LOCAL_RAW_VALIDATOR variant=$variant rc=0 admission=false"
  else
    rc=$?
    echo "REG_LOCAL_RAW_VALIDATOR variant=$variant rc=$rc admission=false"
  fi
  spirv-dis --raw-id "evidence/local-$variant-raw.spv" -o "evidence/local-$variant-raw.spvasm"
done
python3 -B qa/compute_local_register_roundtrip.py derive evidence
for variant in a b; do
  spirv-val --target-env vulkan1.1 "evidence/local-$variant-normalized.spv"
  cmp "evidence/local-$variant-normalized.spv" "evidence/rt-$variant.spv"
done
sha256sum qa/compute_local_register_roundtrip.{py,sh} evidence/*.spv evidence/local-register-receipt.json | tee evidence/local-register-sha256.txt
