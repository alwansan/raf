#!/usr/bin/env bash
# Official HTTPS endpoints only. Do not route around provider rate limits.
# This independent full-player preflight does not change Gradle configuration.
set -euo pipefail
umask 077
scope="${1:?scope}"
d="$(mktemp -d)"
trap 'rm -rf -- "$d"' EXIT
retry_plan() {
    local header="$1" now="$2" value raw seconds epoch
    value="$(awk '
        {sub(/\r$/,"")}
        /^HTTP\/[0-9.]+[ \t]+[0-9][0-9][0-9]/ {status=$2;n=0;v="";next}
        tolower($0) ~ /^retry-after:/ {
            n++;v=$0;sub(/^[^:]*:[ \t]*/,"",v);sub(/[ \t]+$/,"",v)
        }
        END {
            if(status!="429" || n>1) print "INVALID";
            else if(n==0) print "MISSING";
            else print "VALUE:" v;
        }' "$header")"
    case "$value" in
        INVALID) printf 'BLOCK:INVALID\n';return ;;
        MISSING) printf 'WAIT:300:MISSING\n';return ;;
        VALUE:*) raw="${value#VALUE:}" ;;
        *) printf 'BLOCK:INVALID\n';return ;;
    esac
    if [[ "$raw" =~ ^[0-9]+$ ]]; then
        if [ "${#raw}" -gt 9 ]; then printf 'BLOCK:EXCEEDS_BOUND\n';return;fi
        seconds=$((10#$raw))
    elif [[ "$raw" =~ ^[A-Za-z]{3},\ [0-9]{2}\ [A-Za-z]{3}\ [0-9]{4}\ [0-9]{2}:[0-9]{2}:[0-9]{2}\ GMT$ ]]; then
        if ! epoch="$(LC_ALL=C date -u -d "$raw" +%s 2>/dev/null)"; then printf 'BLOCK:INVALID\n';return;fi
        seconds=$((epoch-now))
    else
        printf 'BLOCK:INVALID\n';return
    fi
    if [ "$seconds" -gt 600 ]; then printf 'BLOCK:EXCEEDS_BOUND\n';return;fi
    # A Retry-After value is a lower bound; avoid a burst after short hints.
    if [ "$seconds" -lt 300 ]; then seconds=300;fi
    printf 'WAIT:%s:SERVER_HINT\n' "$seconds"
}
self_test() {
    local header="$d/test.header" now=1796896800 cases=0
    check() {
        local expected="$1" raw="$2"
        printf '%b' "$raw" > "$header"
        test "$(retry_plan "$header" "$now")" = "$expected"
        cases=$((cases+1))
    }
    check WAIT:300:MISSING 'HTTP/2 429\r\n\r\n'
    check WAIT:300:SERVER_HINT 'HTTP/2 429\r\nretry-after: 15\r\n\r\n'
    check WAIT:300:SERVER_HINT 'HTTP/1.1 429 Too Many Requests\r\nRetry-After: 000\r\n\r\n'
    check WAIT:600:SERVER_HINT 'HTTP/2 429\r\nRetry-After:600\r\n'
    check BLOCK:EXCEEDS_BOUND 'HTTP/2 429\r\nRetry-After: 601\r\n'
    check BLOCK:EXCEEDS_BOUND 'HTTP/2 429\r\nRetry-After: 99999999999\r\n'
    local future past
    future="$(LC_ALL=C date -u -d "@$((now+420))" '+%a, %d %b %Y %H:%M:%S GMT')"
    past="$(LC_ALL=C date -u -d "@$((now-60))" '+%a, %d %b %Y %H:%M:%S GMT')"
    check WAIT:420:SERVER_HINT "HTTP/2 429\r\nRetry-After: $future\r\n"
    check WAIT:300:SERVER_HINT "HTTP/2 429\r\nRetry-After: $past\r\n"
    check BLOCK:INVALID 'HTTP/2 429\r\nRetry-After: -1\r\n'
    check BLOCK:INVALID 'HTTP/2 429\r\nRetry-After: 10\r\nRetry-After: 20\r\n'
    check WAIT:300:MISSING 'HTTP/1.1 302 Found\r\nRetry-After: 9999\r\n\r\nHTTP/2 429\r\n\r\n'
    check BLOCK:INVALID 'HTTP/2 200\r\nRetry-After: 10\r\n'
    printf 'RAFT_NATIVE_MAVEN_POLICY_SELF_TEST cases=%s network=false\n' "$cases"
}
if [ "$scope" = --self-test ]; then
    test "$#" = 1;self_test;exit 0
fi
case "$scope" in host|editor_image) ;; *) exit 2;; esac
# Optional explicit earliest next request derived from a prior actual failure.
if [ "$#" = 2 ]; then
    test "$scope" = host
    [[ "$2" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$ ]]
    earliest="$(date -u -d "$2" +%s)"
    now="$(date -u +%s)"
    delay=$((earliest-now))
    if [ "$delay" -gt 600 ]; then
        printf 'RAFT_NATIVE_MAVEN_COOLDOWN scope=host decision=BLOCK_EXCEEDS_BOUND\n';exit 1
    fi
    if [ "$delay" -gt 0 ]; then
        printf 'RAFT_NATIVE_MAVEN_COOLDOWN scope=host wait_seconds=%s\n' "$delay"
        sleep "$delay"
    fi
else
    test "$#" = 1
fi
probe() {
    local label="$1" url="$2" code rc attempt plan decision delay reason header="$d/response.headers"
    for attempt in 1 2; do
        : > "$header"
        rc=0
        code="$(curl --disable --silent --location --max-redirs 5 --connect-timeout 15 --max-time 45 --proto '=https' --proto-redir '=https' --dump-header "$header" --output /dev/null --write-out '%{http_code}' "$url" 2>/dev/null)" || rc=$?
        [[ "$code" =~ ^[0-9]{3}$ ]] || code=000
        printf 'RAFT_NATIVE_MAVEN_PROBE scope=%s repository=%s attempt=%s curl_exit=%s http=%s\n' "$scope" "$label" "$attempt" "$rc" "$code"
        if [ "$rc" = 0 ] && [ "$code" = 200 ]; then return 0;fi
        if [ "$rc" != 0 ] || [ "$code" != 429 ]; then return 1;fi
        if [ "$attempt" = 2 ]; then
            printf 'RAFT_NATIVE_MAVEN_RATE_LIMIT scope=%s repository=%s decision=STOP_SECOND_429\n' "$scope" "$label";return 1
        fi
        plan="$(retry_plan "$header" "$(date -u +%s)")"
        IFS=: read -r decision delay reason <<< "$plan"
        if [ "$decision" != WAIT ]; then
            printf 'RAFT_NATIVE_MAVEN_RATE_LIMIT scope=%s repository=%s decision=STOP_%s\n' "$scope" "$label" "$delay"
            return 1
        fi
        [[ "$delay" =~ ^[0-9]+$ ]] && [ "$delay" -ge 300 ] && [ "$delay" -le 600 ]
        printf 'RAFT_NATIVE_MAVEN_RATE_LIMIT scope=%s repository=%s decision=WAIT wait_seconds=%s basis=%s\n' "$scope" "$label" "$delay" "$reason"
        sleep "$delay"
    done
    return 1
}
# Check the previously blocked endpoint first, and stop on failure.
probe maven_central https://repo.maven.apache.org/maven2/
probe google_maven https://dl.google.com/dl/android/maven2/master-index.xml
probe gradle_plugin_portal https://plugins.gradle.org/m2/
printf 'RAFT_NATIVE_MAVEN_PREFLIGHT scope=%s pass=true official_https=true\n' "$scope"
