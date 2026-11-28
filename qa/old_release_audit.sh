#!/usr/bin/env bash
# Historical public early-test release, static admission only.
# No OBB/XAPK acquisition, APK installation/execution, or artifact publication.
set -euo pipefail
[[ "${GITHUB_REPOSITORY:-}" == alwansan/raf ]]
[[ "${GITHUB_REF:-}" == refs/heads/qa/android-emulator ]]
tag=android-early-test-44053092399-1
tmp=$(mktemp -d "${RUNNER_TEMP:?}/raft-old-audit.XXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
apk="$tmp/Raft-Android-Test.apk"
gh release download "$tag" --repo alwansan/raf --dir "$tmp" \
  --pattern Raft-Android-Test.apk --pattern delivery.json --pattern SHA256SUMS
cd "$tmp"
sha256sum --check --strict <<'SUMS'
bcd1afd47ec5b482edb57c425639225bf3abc8afcda3b06d2b19178eb706e7a8  Raft-Android-Test.apk
e9da140890285fa2006741ba61eea46699ed5e381cf5bdea46a3e0f0859c0acc  delivery.json
df01ee1be493bff25e10aef09f96263aa65d0d168419189576bf239625516644  SHA256SUMS
SUMS
[[ $(stat -c %s "$apk") == 675178937 ]]
python3 - <<'PY'
import json
from pathlib import Path
p = json.loads(Path("delivery.json").read_text())
if p.get("package") != "com.alwansan.raft.androidtest" or p.get("companion_required") is not True:
    raise SystemExit("Delivery metadata does not match expected package and required companion")
print("DELIVERY_METADATA_MATCH package=com.alwansan.raft.androidtest companion_required=true")
PY
python3 - <<'PY'
import pathlib
expected = {
    "Raft-Android-Test.apk":"bcd1afd47ec5b482edb57c425639225bf3abc8afcda3b06d2b19178eb706e7a8",
    "main.112.com.alwansan.raft.androidtest.obb":"62fe4d5d136911a0b5f96780df41929d1bb727d32406a2c10c95ce364bdd450a",
}
found = {}
for line in pathlib.Path("SHA256SUMS").read_text().splitlines():
    parts = line.strip().split(maxsplit=1)
    if len(parts)==2:
        name=pathlib.PurePosixPath(parts[1].lstrip("*")).name
        if name in expected:
            if name in found:
                raise SystemExit("Duplicate checksum record")
            found[name]=parts[0].lower()
if found != expected:
    raise SystemExit("Logical checksum records do not match release metadata")
print("CHECKSUM_RECORD_MATCH apk=true obb_reference=true obb_bytes_verified=false")
PY
sdk="${ANDROID_SDK_ROOT:-${ANDROID_HOME:-/usr/local/lib/android/sdk}}"
bt="$sdk/build-tools/35.0.0"
if [[ ! -x "$bt/apksigner" || ! -x "$bt/aapt2" ]]; then
  "$sdk/cmdline-tools/latest/bin/sdkmanager" "build-tools;35.0.0"
fi
test -x "$bt/apksigner"
test -x "$bt/aapt2"
"$bt/apksigner" verify --verbose --print-certs "$apk" > "$tmp/signature.txt"
grep -E '^Verifies$|^Verified using v[1-4] scheme|^Signer #[0-9]+ certificate SHA-256 digest:' "$tmp/signature.txt"
grep -Eq '^Signer #[0-9]+ certificate SHA-256 digest: [a-f0-9]{64}$' "$tmp/signature.txt"
"$bt/aapt2" dump badging "$apk" > "$tmp/badging.txt"
grep -E "^package: name='com\.alwansan\.raft\.androidtest' versionCode='112' " "$tmp/badging.txt"
grep -E "^native-code:" "$tmp/badging.txt"
python3 - "$apk" <<'PY'
import sys
import zipfile
with zipfile.ZipFile(sys.argv[1]) as z:
    names = z.namelist()
    if len(names) != len(set(names)):
        raise SystemExit("Duplicate ZIP entries")
    libs = [n for n in names if n.startswith("lib/") and n.endswith(".so")]
    if not libs or any(len(n.split("/")) != 3 or n.split("/")[1] != "arm64-v8a" for n in libs):
        raise SystemExit("Unexpected native library ABI")
    for n in libs:
        with z.open(n) as stream:
            h = stream.read(20)
        if len(h) != 20 or h[:4] != b"\x7fELF" or h[4] != 2 or h[5] != 1 or int.from_bytes(h[18:20], "little") != 183:
            raise SystemExit("Native library ELF does not match AArch64")
    for required in ("libil2cpp.so","libunity.so"):
        if "lib/arm64-v8a/" + required not in libs:
            raise SystemExit("Missing expected Unity native library")
    print(f"APK_NATIVE_STRUCTURE_PASS abi=arm64-v8a elf_count={len(libs)} il2cpp=true unity=true")
PY
echo "HISTORICAL_APK_STATIC_ADMISSION_PASS tag=$tag version_code=112 obb_required=true installed=false launched=false signer_identity_pinned_by_apk_hash=true"
