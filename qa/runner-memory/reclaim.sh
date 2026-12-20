#!/usr/bin/env bash
# Called only after source, texture-array and final runtime parity gates.
set -euo pipefail
[[ "${RUNNER_ENVIRONMENT:-}" == github-hosted && "${RUNNER_OS:-}" == Linux ]]
[[ "${GITHUB_REPOSITORY:-}" == alwansan/raf ]]
work=$(realpath -e "${GITHUB_WORKSPACE:?}")
tmp=$(realpath -e "${RUNNER_TEMP:?}")
[[ "$work" != / && "$tmp" != / && "$tmp" != "$work" ]]
candidate="$work/unity-candidate"
exported="$tmp/project/ExportedProject"
for d in "$candidate" "$tmp/project" "$exported" "$work/zip2-original" "$tmp/input" "$tmp/w1-original"; do
    [[ -d "$d" && "$(realpath -e "$d")" == "$d" ]]
done
test -s "$candidate/Assets/Editor/RaftAndroid/AndroidNativeBuild.cs"
test -s "$candidate/ProjectSettings/ProjectSettings.asset"
test -s "$work/zip2-original/RAFT_FILE_MANIFEST.tsv"
# Never remove source copies if the final candidate depends on external links.
if [[ -n "$(find "$candidate" -type l -print -quit)" ]]; then exit 1; fi
for d in "$exported" "$work/zip2-original" "$tmp/input" "$tmp/w1-original"; do
    [[ "$work/" != "$d/"* && "$tmp/" != "$d/"* ]]
done
before=$(df -Pk "$work" | awk 'NR==2 {print $4}')
# The verified export copy is byte-identical; compare contents, not mtimes.
diff -qr "$exported" "$candidate" >/dev/null
rm -rf -- "$exported" "$tmp/input" "$tmp/w1-original" "$work/zip2-original"
after=$(df -Pk "$work" | awk 'NR==2 {print $4}')
echo "RAFT_DISK_RECLAIM before_kib=$before after_kib=$after delta_kib=$((after-before))"
