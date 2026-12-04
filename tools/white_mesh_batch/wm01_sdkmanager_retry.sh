#!/usr/bin/env bash
# Retry only the observed Android SDK archive-preparation error. Never retry a guest test.
set -euo pipefail
prefix=${1:?evidence log prefix required}
shift
(( $# > 0 )) || exit 2
mkdir -p "$(dirname "$prefix")"
for attempt in 1 2 3; do
  log="$prefix-attempt-$attempt.log"
  echo "SDK_INSTALL_ATTEMPT attempt=$attempt max=3"
  if sdkmanager "$@" 2>&1 | tee "$log"; then
    statuses=("${PIPESTATUS[@]}")
  else
    statuses=("${PIPESTATUS[@]}")
  fi
  rc=${statuses[0]}
  if (( statuses[1] != 0 )); then
    echo "SDK_INSTALL_LOG_FAILURE attempt=$attempt" >&2
    exit "${statuses[1]}"
  fi
  archive=0
  if grep -Fq 'Error on ZipFile unknown archive' "$log"; then archive=1; fi
  if (( rc == 0 && archive == 0 )); then
    echo "SDK_INSTALL_PASS attempt=$attempt"
    exit 0
  fi
  if (( rc == 0 )); then rc=1; fi
  if (( archive == 0 || attempt == 3 )); then
    echo "SDK_INSTALL_FAIL attempt=$attempt rc=$rc archive_error=$archive" >&2
    exit "$rc"
  fi
  echo "SDK_INSTALL_RETRY attempt=$attempt reason=archive_preparation_error rc=$rc"
  sleep "$((attempt * 5))"
done
exit 1
