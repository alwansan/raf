#!/usr/bin/env bash
set -euo pipefail
[[ "$(uname -m)" == x86_64 ]]
mkdir -p evidence
if ! command -v glslangValidator >/dev/null || ! command -v spirv-val >/dev/null || ! command -v spirv-dis >/dev/null; then
  sudo apt-get update -qq
  sudo apt-get install -y --no-install-recommends glslang-tools spirv-tools
fi
glslangValidator --version | tee evidence/glslang-version.txt
spirv-val --version | tee evidence/spirv-tools-version.txt
sha256sum -c <<'SUM'
80d23b4a2b8a3898054b85490fd3f45c79133e0e6a4533e3d5d94abdeb23a162  qa/compute_entry_validate.py
4626d9c38400c0924b35166cb097af88a06297d7c6f2fe3ecef59f4595f40321  qa/compute_same_name_metadata.py
SUM
for profile in default retained; do
  options=()
  if [[ "$profile" == retained ]]; then options=(-Od); fi
  for variant in raw mapped; do
    mapping=()
    if [[ "$variant" == mapped ]]; then mapping=(-DQA_EXPLICIT=1); fi
    path="evidence/$profile-$variant"
    glslangValidator -D -V --target-env vulkan1.1 -S comp -e Kernel -o "$path.spv" "${options[@]}" "${mapping[@]}" qa/compute_register_namespace.hlsl
    spirv-dis --raw-id "$path.spv" -o "$path.spvasm"
    if [[ "$variant" == mapped ]]; then
      spirv-val --target-env vulkan1.1 "$path.spv"
      echo "NSR_VALIDATION profile=$profile variant=$variant rc=0"
    else
      rc=0
      spirv-val --target-env vulkan1.1 "$path.spv" > "$path-validation.txt" 2>&1 || rc=$?
      echo "NSR_VALIDATION profile=$profile variant=$variant rc=$rc diagnostic_only=true"
    fi
  done
done
python3 -B qa/compute_register_namespace_validate.py derive evidence
for profile in default retained; do
  spirv-val --target-env vulkan1.1 "evidence/$profile-derived.spv"
  spirv-dis --raw-id "evidence/$profile-derived.spv" -o "evidence/$profile-derived.spvasm"
done
python3 -B qa/compute_register_namespace_validate.py finish evidence
sha256sum qa/compute_register_namespace.hlsl qa/compute_register_namespace_validate.py qa/compute_register_namespace.sh evidence/*.spv evidence/*.spvasm evidence/namespace-receipt.json | tee evidence/sha256.txt
