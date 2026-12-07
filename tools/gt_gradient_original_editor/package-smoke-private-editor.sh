#!/usr/bin/env bash
# Guard the source-free package compile smoke; keep compiler output private.
set -euo pipefail
real="$(cat /opt/gt-real-unity-editor)"
args=("$@")
target=0
run_id=
log_index=-1
log_count=0
for ((i=0;i<${#args[@]};i++)); do
    case "${args[i],,}" in
        -executemethod) if [[ "${args[i+1]:-}" == GTGradientPackageSmoke.Run ]]; then target=1; fi ;;
        -logfile) log_count=$((log_count+1)); log_index=$((i+1));;
        -gtmiprunid) run_id="${args[i+1]:-}";;
    esac
done
if [[ "$target" == 0 ]]; then exec "$real" "$@"; fi
private=/github/workspace/gt-mip-import-private
test -d "$private" && test -s "$private/query.json" && test -n "$run_id"
test ! -e "$private/editor-output-private"
test "$log_count" = 1 && test "$log_index" -lt "${#args[@]}"
test "${args[log_index]}" = /dev/stdout
umask 077
args[log_index]="$private/editor.log"
# Snapshot the two fixed, source-free inputs after GameCI setup/activation,
# before the targeted editor process. The copies stay private and are deleted.
project=/github/workspace/gt-gradient-editor-project
mkdir -m 0700 "$private/pre-editor"
for pair in 'Packages/manifest.json:manifest.json' 'ProjectSettings/ProjectVersion.txt:ProjectVersion.txt'; do
    src="$project/${pair%%:*}"
    dst="$private/pre-editor/${pair#*:}"
    if [[ -f "$src" && ! -L "$src" ]]; then
        bytes="$(wc -c < "$src")"
        if (( bytes > 0 && bytes <= 1048576 )); then cp -- "$src" "$dst"; fi
    fi
done
printf '%s\n' "$run_id" > "$private/editor-output-private"
exec "$real" "${args[@]}" > "$private/editor-stdout.log" 2>&1
