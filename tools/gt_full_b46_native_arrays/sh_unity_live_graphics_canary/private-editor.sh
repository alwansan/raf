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
        -executemethod) if [[ "${args[i+1]:-}" == MipImportValidation.Run ]]; then target=1; fi ;;
        -logfile) log_count=$((log_count+1)); log_index=$((i+1));;
        -gtmiprunid) run_id="${args[i+1]:-}";;
    esac
done
if [[ "$target" == 0 ]]; then exec "$real" "$@"; fi
private=/github/workspace/gt-mip-import-private
test -d "$private" && test -n "$run_id"
test "$log_count" = 1 && test "$log_index" -lt "${#args[@]}"
test "${args[log_index]}" = /dev/stdout
umask 077
ulimit -c 0
test -d "$private/vktrace" && test ! -L "$private/vktrace"
export VK_LAYER_PATH="/opt/gt-sh-graphics-layer:/usr/share/vulkan/explicit_layer.d:/etc/vulkan/explicit_layer.d"
export VK_INSTANCE_LAYERS=VK_LAYER_GT_sh_graphics_capture
export GT_SH_CAPTURE_DIR="$private/vktrace"
args[log_index]="$private/editor.log"
printf '%s\n' "$run_id" > "$private/editor-output-private"
exec "$real" "${args[@]}" > "$private/editor-stdout.log" 2>&1
