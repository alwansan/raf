#!/usr/bin/env bash
set -euo pipefail
helper=${1:-qa/sdkmanager_retry.sh}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/bin"
cat > "$tmp/bin/sdkmanager" <<'STUB'
#!/usr/bin/env bash
set -eu
[[ $# == 2 && $1 == 'ndk;27.2.12479018' && $2 == 'platform-tools' ]]
n=$(cat "$STATE/count")
n=$((n+1))
printf '%s\n' "$n" > "$STATE/count"
case "$(sed -n "${n}p" "$STATE/sequence")" in
  ok) echo 'installed'; exit 0;;
  archive) echo 'Warning: Error on ZipFile unknown archive.' >&2; exit 9;;
  archive0) echo 'Warning: Error on ZipFile unknown archive.' >&2; exit 0;;
  fatal) echo 'license rejected' >&2; exit 7;;
  *) exit 99;;
esac
STUB
cat > "$tmp/bin/sleep" <<'STUB'
#!/usr/bin/env bash
set -eu
printf '%s\n' "$1" >> "$STATE/sleeps"
STUB
chmod +x "$tmp/bin/"*
export PATH="$tmp/bin:$PATH"
check() {
  local name=$1 expected=$2 count=$3 delays=$4 sequence=$5 rc=0
  export STATE="$tmp/$name"
  mkdir "$STATE"
  printf '0\n' > "$STATE/count"
  printf '%s\n' "$sequence" > "$STATE/sequence"
  : > "$STATE/sleeps"
  bash "$helper" "$STATE/sdk" 'ndk;27.2.12479018' platform-tools > "$STATE/output" 2>&1 || rc=$?
  [[ $rc == "$expected" && $(cat "$STATE/count") == "$count" ]]
  [[ $(paste -sd, "$STATE/sleeps") == "$delays" ]]
  [[ $(find "$STATE" -maxdepth 1 -name 'sdk-attempt-*.log' | wc -l) == "$count" ]]
  if (( expected == 0 )); then
    grep -Fxq "SDK_INSTALL_PASS attempt=$count" "$STATE/output"
  else
    grep -Fq "SDK_INSTALL_FAIL attempt=$count rc=$expected" "$STATE/output"
    ! grep -Fq SDK_INSTALL_PASS "$STATE/output"
  fi
  echo "SDK_RETRY_CONTROL_PASS name=$name attempts=$count rc=$rc"
}
check immediate 0 1 '' 'ok'
check transient 0 2 '5' $'archive\nok'
check twice 0 3 '5,10' $'archive\narchive\nok'
check exhausted 9 3 '5,10' $'archive\narchive\narchive'
check unrelated 7 1 '' 'fatal'
check unrelated_after_retry 7 2 '5' $'archive\nfatal'
check misleading_zero 0 2 '5' $'archive0\nok'
check misleading_zero_exhausted 1 3 '5,10' $'archive0\narchive0\narchive0'
echo 'SDK_RETRY_SELFTEST_PASS controls=8'
