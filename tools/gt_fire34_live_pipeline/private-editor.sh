#!/usr/bin/env bash
# Original assets remain outside Assets until this runner-private guard exists.
set -euo pipefail
real="$(cat /opt/gt-real-unity-editor)"
args=("$@")
target=0
run_id=
log_index=-1
log_count=0
for ((i=0;i<${#args[@]};i++)); do
    case "${args[i],,}" in
        -executemethod) if [[ "${args[i+1]:-}" == Fire34LivePipeline.Run ]]; then target=1; fi ;;
        -logfile) log_count=$((log_count+1)); log_index=$((i+1));;
        -gtfirerunid) run_id="${args[i+1]:-}";;
    esac
done
if [[ "$target" == 0 ]]; then exec "$real" "$@"; fi
private=/github/workspace/gt-fire34-unity-private
test -d "$private" && test -n "$run_id"
test "$log_count" = 1 && test "$log_index" -lt "${#args[@]}"
test "${args[log_index]}" = /dev/stdout
umask 077
mkdir -m 700 "$private/live-api"
export GT_LIVE_CAPTURE_DIR="$private/live-api"
export VK_LAYER_PATH="/opt/gt-fire34-layer:/usr/share/vulkan/explicit_layer.d:/etc/vulkan/explicit_layer.d"
export VK_INSTANCE_LAYERS="VK_LAYER_GT_fire34_draw_observer"
args[log_index]="$private/editor.log"
printf '%s\n' "$run_id" > "$private/editor-output-private"
# Record actual subprocess exit even when a native crash prevents the C# receipt.
# Keep shell crash messages and Unity output inside the disposable private dir.
ulimit -c 0
set +e
{ "$real" "${args[@]}"; } > "$private/editor-stdout.log" 2>&1
rc=$?
set -e
printf '%s\n' "$rc" > "$private/editor-exit-code.tmp"
mv -- "$private/editor-exit-code.tmp" "$private/editor-exit-code"
exit "$rc"
