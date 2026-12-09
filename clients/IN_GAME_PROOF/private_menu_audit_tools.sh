#!/usr/bin/env bash
# Fail early before acquiring original assets. Runner-local Ubuntu HTTPS only.
set -euo pipefail
umask 077
test "$GITHUB_REPOSITORY" = alwansan/raf
test "$GITHUB_REF" = refs/heads/experiment/raft-in-game-proof
d="$RUNNER_TEMP/menu-audit-tools-private"
mkdir "$d"
phase=source
finish() {
  local rc=$?
  printf 'RAFT_INDEPENDENT_MENU_TOOLS_END phase=%s exit=%s\n' "$phase" "$rc"
}
trap finish EXIT
# Build a minimal, runner-local Ubuntu 24.04 (noble) configuration.
# Do not parse or alter unrelated runner sources, keyrings or trust settings.
python3 - "$d/ubuntu.sources" <<'PY'
from pathlib import Path
import shlex,sys
values={}
for line in Path('/etc/os-release').read_text().splitlines():
    if '=' in line and not line.startswith('#'):
        key,value=line.split('=',1)
        parts=shlex.split(value)
        if len(parts)==1:values[key]=parts[0]
assert values.get('ID')=='ubuntu' and values.get('VERSION_CODENAME')=='noble'
keyring=Path('/usr/share/keyrings/ubuntu-archive-keyring.gpg')
assert keyring.is_file() and keyring.stat().st_size>0
records=[]
for uri,suites in (
    ('https://archive.ubuntu.com/ubuntu/','noble noble-updates'),
    ('https://security.ubuntu.com/ubuntu/','noble-security'),
):
    records.append('Types: deb\nURIs: '+uri+'\nSuites: '+suites+
                   '\nComponents: main restricted universe multiverse\n'+
                   'Signed-By: '+str(keyring)+'\n')
Path(sys.argv[1]).write_text('\n'.join(records))
print('RAFT_INDEPENDENT_MENU_TOOLS phase=source pass=true ubuntu_noble=true official_https=true')
PY
# The sources file contains only public URLs and must be readable by _apt.
chmod 0755 "$d"
chmod 0644 "$d/ubuntu.sources"
opts=(-o "Dir::Etc::sourcelist=$d/ubuntu.sources" -o Dir::Etc::sourceparts=- -o Acquire::Retries=1 -o Acquire::https::Timeout=45 -o Acquire::http::Timeout=45 -o Acquire::ForceIPv4=true)
packages=(vkd3d-compiler glslang-tools spirv-tools spirv-cross libvulkan-dev mesa-vulkan-drivers vulkan-validationlayers g++)
phase=pip
timeout 180s python3 -m pip install --user --disable-pip-version-check cryptography==50.0.2 > "$d/pip.log" 2>&1
printf 'RAFT_INDEPENDENT_MENU_TOOLS phase=pip pass=true\n'
phase=apt_update
timeout 300s sudo apt-get "${opts[@]}" update > "$d/update.log" 2>&1
printf 'RAFT_INDEPENDENT_MENU_TOOLS phase=apt_update pass=true https_only=true\n'
phase=apt_install
timeout 600s sudo apt-get "${opts[@]}" -y --no-install-recommends install "${packages[@]}" > "$d/install.log" 2>&1
printf 'RAFT_INDEPENDENT_MENU_TOOLS phase=apt_install pass=true\n'
phase=verify
for tool in vkd3d-compiler glslangValidator spirv-val spirv-dis spirv-cross g++; do
  command -v "$tool" >/dev/null
done
test -n "$(find /usr/share/vulkan/icd.d -maxdepth 1 -name '*lvp*.json' -print -quit)"
for p in "${packages[@]}"; do
  test "$(dpkg-query -W -f='${Status}' "$p")" = 'install ok installed'
done
printf 'RAFT_INDEPENDENT_MENU_TOOLS phase=verify pass=true packages=8\n'
phase=complete
