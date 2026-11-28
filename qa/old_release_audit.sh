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
import copy
import json
from pathlib import Path

# Independently pinned complete-file rows (release notes) and transport rows
# (release asset metadata). The producer at f5115a4... writes SHA256SUMS
# for transport parts, NOT for reassembled multi-part logical files.
apk = "Raft-Android-Test.apk"
obb = "main.112.com.alwansan.raft.androidtest.obb"
xapk = "Raft-Android-Test.xapk"
apk_hash = "bcd1afd47ec5b482edb57c425639225bf3abc8afcda3b06d2b19178eb706e7a8"
rows = [
    (apk, 675178937, apk_hash, [(675178937, apk_hash)]),
    (obb, 2328611160, "62fe4d5d136911a0b5f96780df41929d1bb727d32406a2c10c95ce364bdd450a", [
        (1073741824, "4e5650034850a80360b72486c975ebf01477724b62f1b5ddf6d673cf2b3d24e2"),
        (1073741824, "438e258064a698e88975cc0fa5ac578e20f1b6ae19ff3fedfd8d8990695c9142"),
        (181127512, "7f661a6a44ae76030c1eb152090dd37c80eb87bc75901bada4fbc3d8523af5a9"),
    ]),
    (xapk, 3003791382, "85227d884d6acc906fef81430182fc8c1a7d1ad620b4502652faebdb20e58708", [
        (1073741824, "9623c30b3516ff9f328b5e43ce84da905eae490aef802327bfd6df90aeb67088"),
        (1073741824, "8b83983826c568a764a1e9057e600f5a991f311c76b244248111f887c9df36af"),
        (856307734, "1d2b158855dac18ab3336fc7b24e1ed98db8920ce5079e64ae248614ed2778fb"),
    ]),
]
records = []
for name, size, digest, pieces in rows:
    if sum(n for n, _ in pieces) != size:
        raise SystemExit("Pinned transport lengths do not sum to logical length")
    parts = [
        dict(name=name if len(pieces) == 1 else f"{name}.part{i:03d}",
             bytes=n, sha256=h)
        for i, (n, h) in enumerate(pieces, 1)
    ]
    records.append(dict(name=name, bytes=size, sha256=digest, parts=parts))
expected = dict(schema=1, package="com.alwansan.raft.androidtest",
                version_code="112", companion_required=True, files=records,
                transport_only_parts=True, device_install_verified=False)
expected_sums = "".join(
    f"{part['sha256']}  {part['name']}\n"
    for row in records for part in row["parts"]
).encode("ascii")

def validate(delivery, sums):
    if delivery != expected:
        raise ValueError("Logical files or ordered transport metadata mismatch")
    if sums != expected_sums:
        raise ValueError("Transport checksum records mismatch")

# Verify negative controls independently of downloaded material.
def reject(label, delivery, sums):
    try:
        validate(delivery, sums)
    except ValueError:
        print(f"METADATA_CONTROL_REJECTED {label}")
        return
    raise SystemExit(f"Metadata negative control accepted: {label}")

validate(expected, expected_sums)
bad = copy.deepcopy(expected)
bad["files"][1]["sha256"] = bad["files"][1]["parts"][0]["sha256"]
reject("logical_digest_replaced_by_part", bad, expected_sums)
bad = copy.deepcopy(expected)
bad["files"][1]["parts"].reverse()
reject("transport_order", bad, expected_sums)
bad = copy.deepcopy(expected)
bad["files"][1]["parts"].pop()
reject("missing_companion_part", bad, expected_sums)
bad = copy.deepcopy(expected)
bad["files"][1]["parts"][0]["sha256"] = "0" * 64
reject("transport_digest", bad, expected_sums)
bad = copy.deepcopy(expected)
bad["companion_required"] = False
reject("companion_required", bad, expected_sums)
first = records[1]["parts"][0]
logical_line = f"{records[1]['sha256']}  {obb}\n".encode("ascii")
part_line = f"{first['sha256']}  {first['name']}\n".encode("ascii")
reject("logical_record_in_transport_sums", expected,
       expected_sums.replace(part_line, logical_line))
reject("duplicate_transport_record", expected, expected_sums + part_line)
reject("missing_transport_record", expected, expected_sums.replace(part_line, b""))

# Raw delivery.json, SHA256SUMS and APK have already passed their pinned
# SHA-256 byte checks above. Here compare BOTH metadata layers exactly.
validate(json.loads(Path("delivery.json").read_text()),
         Path("SHA256SUMS").read_bytes())
print("DELIVERY_METADATA_MATCH package=com.alwansan.raft.androidtest version_code=112 companion_required=true")
print("CHECKSUM_RECORD_MATCH logical_files=3 transport_parts=7 apk_bytes_verified=true obb_reference=true obb_bytes_verified=false xapk_bytes_verified=false")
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
echo "HISTORICAL_APK_STATIC_ADMISSION_PASS tag=$tag version_code=112 obb_required=true obb_bytes_verified=false companion_admission=false installed=false launched=false signer_identity_pinned_by_apk_hash=true"
