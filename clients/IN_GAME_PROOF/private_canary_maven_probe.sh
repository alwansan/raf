#!/usr/bin/env bash
# Public official endpoints only. No credentials, raw URLs/errors, or TLS bypass.
set -euo pipefail
umask 077
scope="$1"
case "$scope" in host|editor_image) ;; *) exit 2;; esac
probe() {
  local label="$1" url="$2" code rc attempt
  for attempt in 1 2 3; do
    set +e
    code="$(curl --disable --silent --location --max-redirs 5 --connect-timeout 15 --max-time 45 --proto '=https' --proto-redir '=https' --output /dev/null --write-out '%{http_code}' "$url" 2>/dev/null)"
    rc=$?
    set -e
    [[ "$code" =~ ^[0-9]{3}$ ]] || code=000
    printf 'RAFT_INDEPENDENT_MAVEN_PROBE scope=%s repository=%s attempt=%s curl_exit=%s http=%s\n' "$scope" "$label" "$attempt" "$rc" "$code"
    if [ "$rc" -eq 0 ] && [ "$code" = 200 ]; then return 0; fi
    if [ "$attempt" -lt 3 ]; then sleep $((attempt*5)); fi
  done
  return 1
}
ok=1
probe google_maven https://dl.google.com/dl/android/maven2/master-index.xml || ok=0
probe maven_central https://repo.maven.apache.org/maven2/ || ok=0
probe gradle_plugin_portal https://plugins.gradle.org/m2/ || ok=0
test "$ok" = 1
