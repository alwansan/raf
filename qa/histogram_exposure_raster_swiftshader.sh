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
  echo "HEX_JOB_EXIT phase=$phase rc=$rc"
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
sha256sum -c <<'SUM'
23bea132dba4c5bddf5c5bf86542dcd8ffae134bc9d975989f36655d8a60df8b  qa/histogram_probe_clear.comp
c76b3e51d81fe77c2cacfcb05d519cad254483f878e083045c1557fce701fc07  qa/histogram_probe_gather.comp
7b138b071115c9aae605d28ed1fd33867b7f995bc6f226101961dfaff9d6386e  qa/histogram_exposure_reduce.comp
edf68129a288ac7bf78b75cb465a303c22d7f5b0a9432f2cb9b4bf9653566744  qa/histogram_exposure_probe.c
628b579cc865178bcb4a2bd1c1826a6d5332e4c89a1cdee3fc40950116b6bb84  qa/histogram_exposure_submission_probe.c
5602c39d55545906ee9b40a3149b1a0e61138a1d91ed2f5f8cffc298b544f5db  qa/histogram_exposure_consumer.comp
2c0835abf8303ee4adeb15c09d0a23d6d2d052fe3f3a4339b6806183f20465fe  qa/histogram_exposure_consumer_probe.c
ca607f22d435b0d302aa80f5d53086110b195a727428653bdc3fd1514b118005  qa/bc_particle_raster.vert
d48df887b9dd112a69c5b1c4ed8dae2fb78ecd67737f2913e252c4f7a607ebd8  qa/histogram_exposure_raster.frag
a40bc0b1ccb80479f3e59f137bb7a2dcef129db34f5ef77a26fd9fe80618d7d4  qa/histogram_exposure_raster_probe.c
SUM
for k in clear gather; do
  glslangValidator -V --target-env vulkan1.0 -S comp -o "$tmp/$k.spv" "qa/histogram_probe_$k.comp"
  spirv-val --target-env vulkan1.0 "$tmp/$k.spv"
done
(cd "$tmp"; sha256sum -c <<'SUM'
69726454b7daa262ba9650b84f7c72fac8a78db9ce6d8e4adbe77751e2168267  clear.spv
a1f1028dc9b6841ff4c7fdfa22ac3a49e45407116e38f0a928fd19a9f1038d79  gather.spv
SUM
)
glslangValidator -V --target-env vulkan1.0 -S comp -o "$tmp/reduce.spv" qa/histogram_exposure_reduce.comp
spirv-val --target-env vulkan1.0 "$tmp/reduce.spv"
(cd "$tmp"; sha256sum -c <<'SUM'
b5fd60e4025d749cbc46f902d8915b7f6b5a5e095c980b0bf648f33d8f477649  reduce.spv
SUM
)
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1])
with (p/"histogram_exposure_spirv.h").open("w") as f:
    f.write("#include <stdint.h>\n")
    for name in ("clear","gather","reduce"):
        data=(p/(name+".spv")).read_bytes()
        assert len(data)>=20 and len(data)%4==0
        words=struct.unpack("<"+"I"*(len(data)//4),data)
        assert words[0]==0x07230203
        f.write("static const uint32_t hist_"+name+"[]={"+",".join(f"0x{x:08x}u" for x in words)+"};\n")
PY
(cd "$tmp"; sha256sum -c <<'SUM'
4275eb072ebc439558fd4f38748817ce684bf68ca1ee822803ae265f5889a94d  histogram_exposure_spirv.h
SUM
)
sha256sum qa/histogram_probe_clear.comp qa/histogram_probe_gather.comp qa/histogram_exposure_reduce.comp qa/histogram_exposure_probe.c "$tmp/"*.spv "$tmp/histogram_exposure_spirv.h" | tee evidence/hex-shaders.txt
glslangValidator -V --target-env vulkan1.0 -S comp -o "$tmp/consumer.spv" qa/histogram_exposure_consumer.comp
spirv-val --target-env vulkan1.0 "$tmp/consumer.spv"
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1])
data=(p/"consumer.spv").read_bytes()
assert len(data)>=20 and len(data)%4==0
words=struct.unpack("<"+"I"*(len(data)//4),data)
assert words[0]==0x07230203
(p/"histogram_exposure_consumer_spirv.h").write_text("#include <stdint.h>\nstatic const uint32_t hist_consumer[]={"+",".join(f"0x{x:08x}u" for x in words)+"};\n")
PY
sha256sum qa/histogram_exposure_consumer.comp "$tmp/consumer.spv" "$tmp/histogram_exposure_consumer_spirv.h" | tee evidence/hex-consumer-shader.txt
glslangValidator -V --target-env vulkan1.0 -S vert -o "$tmp/raster_vert.spv" qa/bc_particle_raster.vert
glslangValidator -V --target-env vulkan1.0 -S frag -o "$tmp/raster_frag.spv" qa/histogram_exposure_raster.frag
for stage in vert frag; do spirv-val --target-env vulkan1.0 "$tmp/raster_$stage.spv"; done
(cd "$tmp"; sha256sum -c <<'SUM'
5d3f02d31bc27c30d1d1a629440169629472c677d642937a863e656c7898ef99  consumer.spv
4de2a13b9704273ae5eba1a7d27a48370c080a3f58f9483eace2d3fe839872c8  histogram_exposure_consumer_spirv.h
9302f1b4f15fb2f52d20a0ce5d4bb66fdd98f8c6e4dfc330c1da077ae6ede8e9  raster_vert.spv
SUM
)
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1])
with (p/"histogram_exposure_raster_spirv.h").open("w") as f:
    f.write("#include <stdint.h>\n")
    for name in ("raster_vert","raster_frag"):
        data=(p/(name+".spv")).read_bytes()
        assert len(data)>=20 and len(data)%4==0
        words=struct.unpack("<"+"I"*(len(data)//4),data)
        assert words[0]==0x07230203
        f.write("static const uint32_t hist_"+name+"[]={"+",".join(f"0x{x:08x}u" for x in words)+"};\n")
PY
(cd "$tmp"; sha256sum -c <<'SUM'
c6c7aa72cb87567c12b2fe1c8fdfd750848ff3833cd4ed525e878fe4a277d95c  raster_frag.spv
6645192b111bf8c1e1770b3b47008a36abac599c2e365f170e32aeee9d715f38  histogram_exposure_raster_spirv.h
SUM
)
sha256sum qa/histogram_exposure_raster.frag "$tmp/raster_vert.spv" "$tmp/raster_frag.spv" "$tmp/histogram_exposure_raster_spirv.h" | tee evidence/hex-raster-shaders.txt
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then sdkmanager "ndk;$ndk"; fi
test -x "$cc"
"$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" qa/histogram_exposure_raster_probe.c -lvulkan -lm -o "$tmp/hex"
(cd "$tmp"; sha256sum -c <<'SUM'
70fb022b8cac2e082b5a3fa1dc7b361419782f39b49b7852479c46db812a48d9  hex
SUM
)
echo "HEX_RASTER_IDENTITY_PASS source=10 spirv=6 header=3 executable=1 reference_run=46875361639"
readelf -h "$tmp/hex" | tee evidence/hex-elf.txt
grep -Fq 'Advanced Micro Devices X86-64' evidence/hex-elf.txt
sha256sum qa/histogram_exposure_probe.c qa/histogram_exposure_submission_probe.c qa/histogram_exposure_consumer_probe.c qa/histogram_exposure_raster_probe.c "$tmp/hex" | tee evidence/hex-host-sha256.txt
remote=/data/local/tmp/raft-qa-hex
phase=guest
adb push "$tmp/hex" "$remote"
adb shell chmod 700 "$remote"
expected=$(sha256sum "$tmp/hex" | cut -d ' ' -f1)
actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
printf 'host=%s\nguest=%s\n' "$expected" "$actual" | tee evidence/hex-executable-sha256.txt
[[ "$actual" == "$expected" ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee evidence/hex-runtime.txt
adb shell rm -f "$remote"
phase=validation
python3 - <<'PY'
from pathlib import Path
import re
lines=Path("evidence/hex-runtime.txt").read_text().splitlines()
backend=[s for s in lines if s.startswith("HEX_BACKEND device=")]
assert len(backend)==1 and re.search(r"SwiftShader",backend[0],re.I) and not re.search(r"llvmpipe|lavapipe",backend[0],re.I)
limit=re.search(r"max_invocations=(\d+)$",backend[0])
assert limit and int(limit.group(1))>=256
def exact(s):assert lines.count(s)==1,s
names=("normal","no_trim","reset_history","swapped_rates","stale_histogram","restored")
next_values=((1083441,791750,927253),(1042440,758764,861513),(1083441,750030,1083441),(1166881,1000176,1166969),(1083441,1146021,1192956),(1083441,791750,927253))
seps=((0,0,0),(1,1,1),(0,1,1),(1,1,1),(0,1,1),(0,0,0))
for mode,name in enumerate(names):
    for frame in range(3):
        shifted=frame==1 and mode!=4
        retained=323 if mode==1 else 259
        weighted=(10878 if shifted else 4418) if mode==1 else (8287 if shifted else 3107)
        first=(20 if shifted else 0) if mode==1 else (24 if shifted else 4)
        last=(60 if shifted else 40) if mode==1 else (39 if shifted else 19)
        sep=seps[mode][frame]
        pat=rf"HEX_FRAME name={name} frame={frame} gathered={0 if mode==4 and frame==1 else 1} bins_bad=0 total=323 retained={retained} weighted={weighted} first={first} last={last} meta_bad=0 history_bad=0 separated={sep} detected={sep} max_micro=(\d+) next_micro=(\d+)"
        matches=[re.fullmatch(pat,x) for x in lines if re.fullmatch(pat,x)]
        assert len(matches)==1 and int(matches[0].group(1))<=2 and abs(int(matches[0].group(2))-next_values[mode][frame])<=2,pat
        # Pinned observed Lavapipe rounded exposure (46875361639), not a new CPU prediction.
        # The same <=2 micro tolerance applies; the rounded integer need not be bit-identical.
    exact(f"HEX_SUBMISSION_CASE name={name} fenced_submissions=3")
    unity=16 if mode==3 else 24
    tone=rf"HEX_TONE_CASE name={name} samples=72 previous_stable=24 previous_detected=24 unity_stable={unity} unity_detected={unity} rgb_bad=0 alpha_bad=0 guard_bad=0 restoration_bad=0 max_micro=([0-3])"
    assert sum(bool(re.fullmatch(tone,x)) for x in lines)==1,tone
    raster=rf"HEX_RASTER_CASE name={name} pixels=72 previous_stable=24 previous_detected=24 unity_stable={unity} unity_detected={unity} rgb_bad=0 parity_bad=0 alpha_bad=0 guard_bad=0 restoration_bad=0 max_micro=([0-3])"
    assert sum(bool(re.fullmatch(raster,x)) for x in lines)==1,raster
    n=sum(seps[mode])
    exact(f"HEX_CASE name={name} frames=3 bins=192 separated={n} detected={n} history_bad=0 guard_bad=0 restoration_bad=0 gather_dispatches={2 if mode==4 else 3} reduce_dispatches=3")
assert sum(x.startswith("HEX_FRAME ") for x in lines)==18
assert sum(x.startswith("HEX_CASE ") for x in lines)==6
assert sum(x.startswith("HEX_SUBMISSION_CASE ") for x in lines)==6
assert sum(x.startswith("HEX_TONE_CASE ") for x in lines)==6
assert sum(x.startswith("HEX_RASTER_CASE ") for x in lines)==6
exact("HEX_RASTER_TARGET format=RGBA32F width=8 height=3 color_attachment=1 transfer_src=1")
exact("HEX_RASTER_PASS cases=6 frames=18 pixels=432 draws=18 stable_controls=280 restored_words=292 format=RGBA32F")
exact("HEX_TONE_PASS cases=6 frames=18 samples=432 consumer_dispatches=18 stable_controls=280 restored_words=292 gpu_state_direct=true")
exact("HEX_PASS cases=6 frames=18 bins=1152 gathered_samples=5491 clear_dispatches=17 gather_dispatches=17 reduce_dispatches=18 restored_words=224 gpu_history=true")
print("HEX_RASTER_CROSS_BACKEND_PASS reference_run=46875361639 frames=18 pixels=432 stable_controls=280 rounded_exposure_tolerance_micro=2 executable_identical=true")
print("HEX_JOB_PASS host=x86_64 guest=x86_64 backend=swiftshader game=false phone=false")
PY
phase=passed
