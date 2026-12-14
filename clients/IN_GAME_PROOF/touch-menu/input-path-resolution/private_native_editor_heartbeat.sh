#!/usr/bin/env bash
# Authored wrapper around the pinned real editor; private build diagnostics only.
set -euo pipefail
real="$(cat /opt/gt-real-unity-editor)"
args=("$@")
target=0
run_id=
log_index=-1
log_count=0
for ((i=0;i<${#args[@]};i++)); do
  case "${args[i],,}" in
    -executemethod) if [[ "${args[i+1]:-}" == RaftIndependentProof.RaftProofBuildEntry.Build ]]; then target=1; fi ;;
    -logfile) log_count=$((log_count+1)); log_index=$((i+1));;
    -gtmiprunid) run_id="${args[i+1]:-}";;
  esac
done
if [[ "$target" == 0 ]]; then exec "$real" "$@"; fi
private=/github/workspace/proof-native-private
test -d "$private"
test -n "$run_id" && test "$(cat "$private/run-id")" = "$run_id"
test "$log_count" = 1 && test "$log_index" -gt 0 && test "$log_index" -lt "$#"
test "${args[log_index]}" = /dev/stdout
test -s "$private/installed.json" && test -s "$private/packet.json"
export RAFT_INDEPENDENT_PROOF_PLAN="$private/installed.json"
export RAFT_INDEPENDENT_PROOF_PACKET="$private/packet.json"
export RAFT_INDEPENDENT_PROOF_RUN="$run_id"
# Deliberate opt-in tied to this disposable build and exact run, not a global flag.
test -f "$private/component-route-opt-in"
test "$(cat "$private/component-route-opt-in")" = "$run_id"
export RAFT_INDEPENDENT_PROOF_COMPONENT_ROUTE=1
# Exact same-run separate opt-in for the tested passive touch witness.
test -f "$private/touch-route-opt-in"
test "$(cat "$private/touch-route-opt-in")" = "$run_id"
export RAFT_INDEPENDENT_PROOF_TOUCH_ROUTE=1
test -f "$private/menu-progression-opt-in"
test "$(cat "$private/menu-progression-opt-in")" = "$run_id"
export RAFT_INDEPENDENT_PROOF_MENU_PROGRESSION=1
test -f "$private/pointer-dispatch-opt-in"
test "$(cat "$private/pointer-dispatch-opt-in")" = "$run_id"
export RAFT_INDEPENDENT_PROOF_POINTER_DISPATCH=1
test -f "$private/receiver-entry-opt-in"
test "$(cat "$private/receiver-entry-opt-in")" = "$run_id"
export RAFT_INDEPENDENT_PROOF_RECEIVER_ENTRY=1
umask 077
args[log_index]="$private/editor.log"
printf '%s\n' "$run_id" > "$private/editor-entered"
ulimit -c 0
monitor=/opt/gt-private-bin/private_editor_heartbeat.sh
test -x "$monitor"
test "$(cat "$private/run-id")" = "$run_id"
[[ "$run_id" =~ ^[0-9]{1,20}-[0-9]{1,10}$ ]]
"$monitor" "$private" "$run_id" "$$" 60 &
monitor_pid=$!
stop_monitor() {
  kill "$monitor_pid" 2>/dev/null || :
  wait "$monitor_pid" 2>/dev/null || :
}
trap stop_monitor EXIT
set +e
"$real" "${args[@]}" > "$private/editor-stdout.log" 2>&1
rc=$?
set -e
stop_monitor
trap - EXIT
printf '%s\n' "$rc" > "$private/editor-exit-code.tmp"
mv -- "$private/editor-exit-code.tmp" "$private/editor-exit-code"
exit "$rc"
