#!/usr/bin/env bash
# Bounded build heartbeat. Never emit private log lines, file names, env or arguments.
set -u
umask 077
export LC_ALL=C
private="$1"
run="$2"
owner="$3"
interval="$4"
[[ "$run" =~ ^[0-9]{1,20}-[0-9]{1,10}$ && "$owner" =~ ^[1-9][0-9]{0,9}$ && "$interval" =~ ^[1-9][0-9]{0,2}$ ]] || exit 2
[[ -d "$private" && -f "$private/run-id" && "$(cat "$private/run-id" 2>/dev/null)" == "$run" ]] || exit 2
sleeper=
trap 'if [[ -n "$sleeper" ]]; then kill "$sleeper" 2>/dev/null || :; fi; exit 0' TERM INT HUP
number() {
  if [[ "$1" =~ ^[0-9]{1,18}$ ]]; then printf '%s' "$1"; else printf '%s' -1; fi
}
file_number() {
  local v
  v="$(cat "$1" 2>/dev/null)" || v=
  number "$v"
}
log_size() {
  local v
  v="$(stat -c %s -- "$1" 2>/dev/null)" || v=
  number "$v"
}
# A positive flag is a bounded observation, not a cause or a completed gate.
in_tail() {
  [[ -f "$1" ]] && tail -c 262144 -- "$1" 2>/dev/null | grep -aE -- "$2" >/dev/null 2>&1
}
either_tail() {
  in_tail "$private/editor.log" "$1" || in_tail "$private/editor-stdout.log" "$1"
}
phases=(ENTRY VULKAN_SET OWNER_INPUT_VALIDATED BUILDER_CALL SDK_REWRITE_PLANNED PREPARE_BEGIN OWNER_OUTPUT_VALIDATED PLAN_VALIDATED ASSETS_VALIDATED SCENE_OPEN RENDERERS_ENUMERATED ANCHORS_VALIDATED BINDING_VALIDATED SCENE_VALIDATED SCENE_RESTORED PREBUILD PREPROCESS_VALIDATED BUILD_COPY_TARGET POSTBUILD)
highest=-1
seq=0
SECONDS=0
while kill -0 "$owner" 2>/dev/null; do
  seq=$((seq+1))
  phase=NONE
  for ((i=highest+1;i<${#phases[@]};i++)); do
    if in_tail "$private/editor.log" "RAFT_PROOF_(CHECKPOINT_|GATE_)${phases[i]} run=${run}([[:space:]]|$)"; then highest=$i; fi
  done
  if ((highest>=0)); then phase="${phases[highest]}"; fi
  compiler=false; disk_signal=false; memory_signal=false; import_signal=false
  either_tail '\berror[[:space:]]+CS[0-9]{4}\b' && compiler=true
  either_tail '[Nn]o space left on device|[Dd]isk full|[Nn]ot enough disk space' && disk_signal=true
  either_tail '[Oo]ut of memory|OutOfMemoryException|[Cc]annot allocate memory|oom-kill' && memory_signal=true
  either_tail '[Ss]tart importing|[Ii]mporting asset|AssetImportWorker|asset pipeline refresh' && import_signal=true
  memory_source=unavailable; mem=-1; limit=-1; swap=-1; oom=-1; oom_kill=-1
  if [[ -r /sys/fs/cgroup/memory.current ]]; then
    memory_source=v2
    mem="$(file_number /sys/fs/cgroup/memory.current)"
    limit="$(file_number /sys/fs/cgroup/memory.max)"
    swap="$(file_number /sys/fs/cgroup/memory.swap.current)"
    oom="$(number "$(awk '$1=="oom" && NF==2 {print $2}' /sys/fs/cgroup/memory.events 2>/dev/null)")"
    oom_kill="$(number "$(awk '$1=="oom_kill" && NF==2 {print $2}' /sys/fs/cgroup/memory.events 2>/dev/null)")"
  elif [[ -r /sys/fs/cgroup/memory/memory.usage_in_bytes ]]; then
    memory_source=v1
    mem="$(file_number /sys/fs/cgroup/memory/memory.usage_in_bytes)"
    limit="$(file_number /sys/fs/cgroup/memory/memory.limit_in_bytes)"
  fi
  free="$(number "$(df -Pk -- "$private" 2>/dev/null | awk 'NR==2 {print $4}')")"
  printf 'RAFT_PRIVATE_EDITOR_HEARTBEAT run=%s seq=%d elapsed_seconds=%d highest_checkpoint_seen=%s editor_bytes=%s stdout_bytes=%s disk_free_kib=%s memory_source=%s memory_bytes=%s memory_limit_bytes=%s swap_bytes=%s cgroup_oom=%s cgroup_oom_kill=%s compiler_signal=%s disk_signal=%s memory_signal=%s import_signal=%s\n' \
    "$run" "$seq" "$SECONDS" "$phase" "$(log_size "$private/editor.log")" "$(log_size "$private/editor-stdout.log")" "$free" "$memory_source" "$mem" "$limit" "$swap" "$oom" "$oom_kill" "$compiler" "$disk_signal" "$memory_signal" "$import_signal"
  sleep "$interval" &
  sleeper=$!
  wait "$sleeper" || :
  sleeper=
done
