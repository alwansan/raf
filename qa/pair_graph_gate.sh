#!/usr/bin/env bash
set -euo pipefail
[[ "$GITHUB_REPOSITORY" == alwansan/raf && "$GITHUB_REF" == refs/heads/qa/android-emulator ]]
mkdir -p evidence
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
if ! command -v glslangValidator >/dev/null || ! command -v spirv-val >/dev/null || ! command -v spirv-dis >/dev/null; then
  sudo apt-get -o APT::Update::Error-Mode=any -o Acquire::Retries=2 update
  sudo apt-get -o Acquire::Retries=2 install -y --no-install-recommends glslang-tools spirv-tools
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
python3 -B qa/compute_register_guest_cross.py derive evidence "$tmp"
for variant in correct crossed restored; do
  spirv-val --target-env vulkan1.1 "evidence/pair-$variant.spv"
  spirv-dis --raw-id "evidence/pair-$variant.spv" -o "evidence/pair-$variant.spvasm"
done
python3 -B qa/compute_register_guest_cross.py structure evidence
sha256sum -c <<'SUM'
73a626706a0fce2b811f007a7b4a2ef78a3a408d13a4f5424adbd8ba30acd599  evidence/pair-correct.spv
9f3df3f3d381031e1e5a3a12badbbd6f8bc70bf92112455165153d1378c4c62c  evidence/pair-crossed.spv
73a626706a0fce2b811f007a7b4a2ef78a3a408d13a4f5424adbd8ba30acd599  evidence/pair-restored.spv
SUM
python3 -B qa/pair_graph_gate.py controls evidence
printf '[[0,8,0,13],[0,9,0,14]]\n' > evidence/expected-pairs.json
python3 -B qa/pair_graph_gate.py check evidence/pair-correct.spv evidence/expected-pairs.json
if python3 -B qa/pair_graph_gate.py check evidence/pair-crossed.spv evidence/expected-pairs.json > evidence/crossed-cli.txt 2>&1; then
  echo "wrong pair admitted"
  exit 2
fi
echo "PAIR_GATE_CLI_PASS correct=accepted crossed=rejected guest=false admission=false"
sha256sum qa/pair_graph_gate.{py,sh} evidence/*.spv evidence/*receipt.json evidence/expected-pairs.json | tee evidence/pair-gate-sha256.txt
