#!/usr/bin/env bash
set -euo pipefail
[[ "$GITHUB_REPOSITORY" == alwansan/raf && "$GITHUB_REF" == refs/heads/qa/android-emulator ]]
abi=x86_64
[[ $(uname -m) == x86_64 ]]
mkdir -p evidence
tmp=$(mktemp -d)
phase=setup
cleanup(){
  rc=$?
  echo "FFTP_JOB_EXIT phase=$phase rc=$rc"
  if [[ -n "${emu_pid:-}" ]]; then kill "$emu_pid" 2>/dev/null || true; wait "$emu_pid" 2>/dev/null || true; fi
  if [[ -n "${avd_root:-}" ]]; then rm -rf "$avd_root"; fi
  rm -rf "$tmp"
}
trap cleanup EXIT
phase=sdk-discovery
root=${ANDROID_SDK_ROOT:-${ANDROID_HOME:-/usr/local/lib/android/sdk}}
if [[ ! -d "$root" ]]; then
  echo "Android SDK unavailable for $(uname -m) at $root"
  ls -l /dev/kvm || true
  exit 2
fi
export ANDROID_HOME="$root" ANDROID_SDK_ROOT="$root"
export PATH="$root/cmdline-tools/latest/bin:$root/platform-tools:$root/emulator:$PATH"
phase=sdk
image="system-images;android-35;google_apis;$abi"
sdkmanager "$image" 'platforms;android-35' 'build-tools;35.0.0' platform-tools emulator
phase=host-dependencies
if [[ "$abi" == x86_64 ]]; then
  qemu="$root/emulator/qemu/linux-x86_64/qemu-system-x86_64"
  test -x "$qemu"
  ldd "$qemu" > evidence/qemu-dependencies-before.txt
  if grep -Fq 'libpulse.so.0 => not found' evidence/qemu-dependencies-before.txt; then
    sudo apt-get update -qq
    sudo apt-get install -y --no-install-recommends libpulse0
  fi
  ldd "$qemu" > evidence/qemu-dependencies-after.txt
  # Raw QEMU ldd does not inherit the emulator launcher's bundled library paths.
  # Retain diagnostics, but use the supported launcher as the execution gate.
  if grep -F '=> not found' evidence/qemu-dependencies-after.txt; then
    echo 'Raw QEMU loader diagnostic only; checking official emulator launcher'
  fi
fi
phase=emulator-launcher
emulator -version 2>&1 | tee evidence/emulator-version.txt
phase=gpu-mode
emulator -help-gpu > evidence/emulator-gpu-help.txt 2>&1
grep -iw swiftshader evidence/emulator-gpu-help.txt
phase=kvm
test -c /dev/kvm
if [[ ! -r /dev/kvm || ! -w /dev/kvm ]]; then
  sudo setfacl -m "u:$(id -un):rw" /dev/kvm
fi
test -r /dev/kvm && test -w /dev/kvm
emulator -accel-check 2>&1 | tee evidence/kvm-check.txt
phase=avd-creation
avd_root=$(mktemp -d)
export ANDROID_USER_HOME="$avd_root/.android"
export ANDROID_EMULATOR_HOME="$ANDROID_USER_HOME"
export ANDROID_SDK_HOME="$avd_root"
export ANDROID_AVD_HOME="$ANDROID_USER_HOME/avd"
mkdir -p "$ANDROID_AVD_HOME"
printf 'no\n' | avdmanager create avd -n raft-qa -k "$image" -p "$ANDROID_AVD_HOME/raft-qa.avd" --force 2>&1 | tee evidence/avd-create.txt
ls -la "$ANDROID_AVD_HOME" | tee evidence/avd-directory.txt
test -s "$ANDROID_AVD_HOME/raft-qa.ini"
test -s "$ANDROID_AVD_HOME/raft-qa.avd/config.ini"
emulator -list-avds | tee evidence/avd-list.txt
grep -Fx raft-qa evidence/avd-list.txt
phase=boot
emulator -avd raft-qa -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -gpu swiftshader -accel on > evidence/emulator.log 2>&1 &
emu_pid=$!
export ANDROID_SERIAL=emulator-5554
deadline=$((SECONDS + 420))
booted=0
while (( SECONDS < deadline )); do
  if ! kill -0 "$emu_pid" 2>/dev/null; then
    echo 'Emulator process exited before Android booted'
    exit 2
  fi
  if [[ $(timeout -k 2s 8s adb get-state 2>/dev/null || true) == device ]]; then
    if [[ $(timeout -k 2s 8s adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true) == 1 ]]; then
      booted=1
      break
    fi
  fi
  sleep 2
done
if (( booted != 1 )); then
  echo 'Android boot deadline exceeded'
  exit 2
fi
echo 'Android reported sys.boot_completed=1'
guest=$(adb shell getprop ro.product.cpu.abi | tr -d '\r')
[[ "$guest" == "$abi" ]]
{ uname -m; adb shell getprop ro.build.fingerprint; adb shell getprop ro.build.version.sdk; adb shell getprop ro.product.cpu.abilist; adb shell wm size; adb shell pm list features | grep -i vulkan || true; } > evidence/device.txt
timeout 15 adb shell cmd gpu vkjson > evidence/vulkan-reported.json 2>&1 || true


phase=compile
if ! command -v glslangValidator >/dev/null || ! command -v spirv-val >/dev/null; then
  sudo apt-get update -qq
  sudo apt-get install -y --no-install-recommends glslang-tools spirv-tools
fi
# Retain the exact accepted sampler path; only the spectrum producer changes.
sha256sum -c <<'SUM'
488aedc7848efc6943015b218d2c402cdd51817ad902349ea1b1c33a1c496d86  qa/fft512_sample.comp
SUM
sources=(qa/fft512_phase_probe.comp qa/fft512_sample.comp qa/fft512_phase_probe.c)
for src in "${sources[@]}"; do test -s "$src"; done
for fmt in rg16f rg32f rgba16f rgba32f; do
  glslangValidator -V --target-env vulkan1.0 -S comp -DFMT="$fmt" -o "$tmp/fft_$fmt.spv" "${sources[0]}"
  spirv-val --target-env vulkan1.0 "$tmp/fft_$fmt.spv"
done
glslangValidator -V --target-env vulkan1.0 -S comp -o "$tmp/sample.spv" "${sources[1]}"
spirv-val --target-env vulkan1.0 "$tmp/sample.spv"
(cd "$tmp"; sha256sum -c <<'SUM'
692f55122ea599fb05bf28de2233ec1f5681e1f5a06ae44f48e5db3465b46b98  sample.spv
SUM
)
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1])
with (p/"fft512_phase_spirv.h").open("w") as f:
    f.write("#include <stdint.h>\n")
    for name in ("fft_rg16f","fft_rg32f","fft_rgba16f","fft_rgba32f","sample"):
        data=(p/(name+".spv")).read_bytes()
        assert len(data)>=20 and len(data)%4==0
        w=struct.unpack("<"+"I"*(len(data)//4),data)
        assert w[0]==0x07230203
        f.write("static const uint32_t "+name+"_spv[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
sha256sum "${sources[@]}" "$tmp/"*.spv "$tmp/fft512_phase_spirv.h" | tee evidence/fftp-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" "${sources[2]}" -lvulkan -lm -o "$tmp/fftp"
readelf -h "$tmp/fftp" | tee evidence/fftp-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/fftp-elf.txt
sha256sum "$tmp/fftp" | tee evidence/fftp-host-sha256.txt
sha256sum -c <<SUM
1e02ab08360bca2a8db9eb12c9f80981e0e624576a9e50c2a85eee2e1f6f03b1  qa/fft512_phase_probe.comp
488aedc7848efc6943015b218d2c402cdd51817ad902349ea1b1c33a1c496d86  qa/fft512_sample.comp
8298942915e4ba477bb76c99a0ab5c96f1bf49170039324f27bb4ddeba31f473  qa/fft512_phase_probe.c
7020188b61ff5864d3c27cabc29607e9477ea071134d8f8b5cf02c83ebe16e71  $tmp/fft_rg16f.spv
146ba86d34760f486ce061fbe24170a2fe8885bca08aa371ecc77dc825506214  $tmp/fft_rg32f.spv
72498048cd761f2532b6913a03c01402de692c69752f6e7894ca399d930900ca  $tmp/fft_rgba16f.spv
c6f569282830a9c80f6b609c2b80e4a887cc113fccb4e7759b3bbf03aa385933  $tmp/fft_rgba32f.spv
692f55122ea599fb05bf28de2233ec1f5681e1f5a06ae44f48e5db3465b46b98  $tmp/sample.spv
25f3b6f9c813e02f34f974c15a92b89206c9dc8a39175528c5c93813f21f2468  $tmp/fft512_phase_spirv.h
2a22796f41a957cc626028dbe825f135a85f910820fc630011a7a7e2aca548f4  $tmp/fftp
SUM
echo 'FFTP_IDENTITY_PASS source=3 spirv=5 header=1 elf=1 reference_run=46846932497'
remote=/data/local/tmp/raft-qa-fftp
phase=guest
adb push "$tmp/fftp" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/fftp" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/fftp-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 300s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/fftp-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 - <<'PY'
from pathlib import Path
import json,re
lines=Path("evidence/fftp-runtime.txt").read_text().splitlines()
prior=json.loads(Path("qa/evidence/fft512_phase_46846932497.json").read_text())
assert (prior["schema"],prior["run"],prior["job"],prior["commit"])==(1,46846932497,143341493849,"bfe71ae22d51478d04120adad702e90df9c5e9eb")
assert prior["conclusion"]=="success" and prior["audit"]["cases"]==20
comparison={}
backend=[x for x in lines if x.startswith("FFTP_BACKEND device=")]
assert len(backend)==1 and re.search(r"SwiftShader",backend[0],re.I) and not re.search(r"llvmpipe|lavapipe",backend[0],re.I) and backend[0].endswith("extended=1")
def exact(s):assert lines.count(s)==1,s
for fmt in ("rg16f","rg32f","rgba16f","rgba32f"):
    exact(f"FFTP_CAP format={fmt} query=0 admitted=1")
    limit=25000 if "16f" in fmt else 200
    for name,frame,negative,sep,groups in (("frame0",0,0,0,512),("stale_frame0",0,0,262130,0),("frame1",1,0,0,512),("wrong_direction",1,1,261752,512),("restored_frame1",1,0,0,512)):
        pat=rf"FFTP_CASE format={fmt} name={name} pixels=262144 frame={frame} negative={negative} row_bad=0 final_bad=0 separated={sep} detected={sep} guard_bad=0 max_micro=(\d+) row_groups={groups} column_groups={groups}"
        matches=[re.fullmatch(pat,l) for l in lines if re.fullmatch(pat,l)]
        assert len(matches)==1 and int(matches[0].group(1))<=limit,pat
        observed=int(matches[0].group(1))
        old=prior["stats"][fmt][name]
        assert (old["separated"],old["detected"],old["row_groups"],old["column_groups"])==(sep,sep,groups,groups)
        comparison.setdefault(fmt,{})[name]={"lavapipe_max_micro":old["max_micro"],"swiftshader_max_micro":observed,"limit_micro":limit}
    exact(f"FFTP_FORMAT_PASS format={fmt} cases=5 pixels=1310720 paired_samples=2621440 reused_images=2")
assert sum(x.startswith("FFTP_CASE ") for x in lines)==20
assert sum(x.startswith("FFTP_CAP ") for x in lines)==4
exact("FFTP_PASS formats=4 cases=20 size=512x512 pixels=5242880 paired_samples=10485760 nonquarter=true reused_images=true")
assert sum(len(x) for x in comparison.values())==20
Path("evidence/fftp-backend-comparison.json").write_text(json.dumps(comparison,sort_keys=True)+"\n")
print("FFTP_AGGREGATE_COMPARE_PASS reference_run=46846932497 cases=20 limits_unchanged=1 raw_pixel_parity_claimed=0",flush=True)
print("FFTP_JOB_PASS host=x86_64 guest=x86_64 backend=swiftshader game=false phone=false")
PY
phase=passed
