#!/usr/bin/env bash
# Ubuntu 24.04 hosted CI only. Ignore unrelated vendor repositories for
# both transactions, without changing any system source or trust settings.
set -euo pipefail
source /etc/os-release
[[ "$ID" == ubuntu && "$VERSION_CODENAME" == noble ]]
sources=/etc/apt/sources.list.d/ubuntu.sources
test -s "$sources"
opts=(
  -o "Dir::Etc::sourcelist=$sources"
  -o 'Dir::Etc::sourceparts=-'
  -o 'Acquire::Retries=3'
  -o 'APT::Update::Error-Mode=any'
)
packages=(vkd3d-compiler spirv-tools spirv-cross glslang-tools
          mesa-vulkan-drivers libvulkan-dev vulkan-validationlayers g++)
sudo apt-get "${opts[@]}" update -qq
sudo apt-get "${opts[@]}" install -y -qq --no-install-recommends "${packages[@]}"
for tool in vkd3d-compiler spirv-val spirv-cross glslangValidator g++; do
  command -v "$tool"
done
test -n "$(find /usr/share/vulkan/icd.d -name '*lvp*.json' -print -quit)"
echo RAFT_NATIVE_GRAPHICS_TOOLS_READY
