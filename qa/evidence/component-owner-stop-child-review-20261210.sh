#!/usr/bin/env bash
set -euo pipefail
# Exact stop_child body from owner blob 8f7778c9cbef0f621ae33e5d26615c7277e71c08.
stop_child() {
  local child="$1" i
  kill "$child" 2>/dev/null || true
  for i in $(seq 1 5); do
    if ! kill -0 "$child" 2>/dev/null; then wait "$child" 2>/dev/null || true; return 0; fi
    sleep 1
  done
  kill -KILL "$child" 2>/dev/null || true
  # Never wait indefinitely on a process stuck in uninterruptible I/O.
  if ! kill -0 "$child" 2>/dev/null; then wait "$child" 2>/dev/null || true; fi
}
# Positive control: actual child receiving TERM and reaped.
/bin/sleep 60 &
child=$!
stop_child "$child"
rc=$?
if kill -0 "$child" 2>/dev/null; then exit 9; fi
printf 'REAL_TERM_REAP rc=%s alive=0\n' "$rc"
# Exact helper under authored process-state stub: signal accepted, still alive.
# This tests the final branch contract, not actual uninterruptible I/O.
(
  calls=0
  kill() { if [[ $1 == -0 ]]; then calls=$((calls+1)); fi; return 0; }
  sleep() { :; }
  wait() { printf 'UNEXPECTED_WAIT\n'; return 99; }
  stop_child 99999
  rc=$?
  [[ "$rc" == 0 && "$calls" == 6 ]]
  printf 'MODELED_STILL_ALIVE rc=%s alive=1 liveness_checks=%s\n' "$rc" "$calls"
)
# Real child resistant to TERM. A successful signal alone is not a reap witness.
python3 -c 'import signal,time; signal.signal(signal.SIGTERM,signal.SIG_IGN); print("READY",flush=True);time.sleep(60)' > ready.txt &
child=$!
trap 'kill -KILL "$child" 2>/dev/null || true; wait "$child" 2>/dev/null || true' EXIT
for i in {1..50}; do [[ $(cat ready.txt) == READY ]] && break; /bin/sleep .02; done
[[ $(cat ready.txt) == READY ]]
stop_child "$child"
rc=$?
alive=0
if kill -0 "$child" 2>/dev/null; then alive=1; fi
printf 'REAL_TERM_RESISTANT rc=%s alive_at_return=%s\n' "$rc" "$alive"
wait "$child" 2>/dev/null || true
trap - EXIT
printf 'OWNER_STOP_CHILD_REVIEW_COMPLETE\n'
