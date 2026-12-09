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
# Retain the runner's Ubuntu suites, components and signed-by keyring;
# exclude unrelated repositories; never disable TLS or apt signatures.
python3 - "$d/ubuntu.sources" <<'PY'
from pathlib import Path
from urllib.parse import urlsplit,urlunsplit
import sys
p=Path('/etc/apt/sources.list.d/ubuntu.sources')
assert p.is_file()
blocks=[]
for block in p.read_text().split('\n\n'):
    if not block.strip():continue
    rows=block.splitlines()
    uris=[i for i,row in enumerate(rows) if row.startswith('URIs:')]
    assert len(uris)==1
    i=uris[0]
    converted=[]
    for raw in rows[i].split()[1:]:
        u=urlsplit(raw)
        assert u.scheme in ('http','https') and u.username is None and u.password is None
        host=u.hostname
        assert host in ('archive.ubuntu.com','security.ubuntu.com','azure.archive.ubuntu.com') or (host and host.endswith('.archive.ubuntu.com'))
        assert u.path.rstrip('/')=='/ubuntu' and u.port is None and not u.query and not u.fragment
        converted.append(urlunsplit(('https',u.netloc,u.path,'','')))
    assert converted
    assert 'Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg' in rows
    rows[i]='URIs: '+' '.join(converted)
    blocks.append('\n'.join(rows))
assert blocks
Path(sys.argv[1]).write_text('\n\n'.join(blocks)+'\n')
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
