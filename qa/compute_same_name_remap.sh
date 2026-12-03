#!/usr/bin/env bash
set -euo pipefail
[[ "$GITHUB_REPOSITORY" == alwansan/raf && "$GITHUB_REF" == refs/heads/qa/android-emulator ]]
mode=${1:?backend required}
[[ "$mode" == lavapipe || "$mode" == swiftshader ]]
abi=x86_64
[[ $(uname -m) == x86_64 ]]
mkdir -p evidence
tmp=$(mktemp -d)
phase=setup
cleanup(){
  rc=$?
  echo "MSG_JOB_EXIT phase=$phase rc=$rc"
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
bash qa/sdkmanager_retry.sh evidence/sdk-base "$image" 'platforms;android-35' 'build-tools;35.0.0' platform-tools emulator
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
grep -iw "$mode" evidence/emulator-gpu-help.txt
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
emulator -avd raft-qa -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -gpu "$mode" -accel on > evidence/emulator.log 2>&1 &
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
sha256sum -c <<'SUM'
ba15dca842cb9be9e7a4b35c50aa4a3bcdf61a3dd13cb165aceae3d6593dc4cf  qa/compute_entry_probe.c
6c238a9f88b8365adf78316fae67af40839068e543b2373c2b79e079eb92a338  qa/compute_entry_probe.spvasm
80d23b4a2b8a3898054b85490fd3f45c79133e0e6a4533e3d5d94abdeb23a162  qa/compute_entry_validate.py
729e7a6114369c360037cf0ece566223454f67c34513457dbb718cc9f1be804a  qa/compute_same_name_generate.py
7e832292437c9098953799ca0c05b52e90b4329a16a6314cda07bc3309176eca  qa/compute_same_name_validate.py
5876b19c0018c51468356bad2b74a71c3ad1d7e8fd0b0f3f4eaafb75d089571a  qa/compute_same_name_aba_generate.py
1bf6194d2fdf995157925239c8f8d322f9a7d5f15fef5e65d0fa5847bdf47b0b  qa/compute_same_name_aba_validate.py
542a5e3660a14b7b22ef5450ddc400a04f8f28c21aae180dcaa8dd8e3d69c2ca  qa/compute_same_name_shared_generate.py
9c4bc85a2a8d89a9cff26676df2397aba8002b9436d63c628ed863020b930d54  qa/compute_same_name_shared_validate.py
6b2fa9375ff2ecda19f89d88a482eb35d65ed8bce6969df69ebada7bb9774e2b  qa/compute_same_name_shape_generate.py
4d827449aee629b3abfa3a6c7ae60a27b9d58d82a9be4e37ba6fdc1fb1e873b5  qa/compute_same_name_shape_validate.py
738fec54d5f48baf1c5a8ac6b7e09b5ad5d3313862a0d63ba1f261f1bb59d65f  qa/compute_same_name_count_generate.py
8d0812a33ceb601b42cf1f37821c0439fd4976c04b9d7466e09bd14e90e3fe1c  qa/compute_same_name_count_validate.py
45dc2bbeeaa87ed7314919ab2f3fded6864142bd89633cafbe797308ccd9fb53  qa/compute_same_name_axis_generate.py
a65aa357a03a006258a6b5479edc734ed76657034ba61fee0cc1d016d2b3ce75  qa/compute_same_name_axis_validate.py
SUM
test "$(git hash-object qa/evidence/compute_entry_47115043921.json)" = 87a961149d3ea115eb59160eb93c306cfd7bcfd3
python3 qa/compute_same_name_axis_generate.py "$tmp"
if ! command -v spirv-as >/dev/null || ! command -v spirv-val >/dev/null || ! command -v spirv-dis >/dev/null; then
  sudo apt-get update -qq
  sudo apt-get install -y --no-install-recommends spirv-tools
fi
for module in a b; do
  source="$tmp/module_$module.spvasm"
  if [[ "$module" == b ]]; then source="$tmp/module_b_shared.spvasm"; fi
  spirv-as --target-env vulkan1.0 "$source" -o "$tmp/module_$module.spv"
  spirv-val --target-env vulkan1.0 "$tmp/module_$module.spv"
  spirv-dis "$tmp/module_$module.spv" -o "evidence/mse-$module.spvasm"
done
! cmp -s "$tmp/module_a.spv" "$tmp/module_b.spv"
python3 -B qa/compute_same_name_shared_validate.py reflect evidence/mse-a.spvasm evidence/mse-b.spvasm
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1])
with (p/"compute_entry_spirv.h").open("w") as f:
    f.write("#include <stdint.h>\n")
    for name in ("a","b"):
        data=(p/f"module_{name}.spv").read_bytes()
        assert len(data)>=20 and len(data)%4==0
        w=struct.unpack("<"+"I"*(len(data)//4),data)
        assert w[0]==0x07230203
        f.write("static const uint32_t entry_"+name+"_spv[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
(cd "$tmp"; sha256sum -c <<'SUM'
b9ce1878c2baab9ca5a6bbe5bda6b3dc116c6da8fe5d3aa259ced86a7dcadb5e  compute_same_name.c
0d3e782580909f16bad10400f66804848d5b2a8b016664c9da774a14cca9eacb  module_a.spvasm
6c333694e60df85a766857857ff551194538ae81a2d217ecb81cda2de977cc40  module_b.spvasm
dd3db1e4638f0250b66a796c3344bee688e5a104355dd3093eecb940d98c6875  module_a.spv
9d962473605d89706b36b0619b40e6268408e3a0b9ecdba6ada34cf63631ce0a  compute_same_name_aba.c
e9998480fc0d043215bb8b84a9922eb4702bcd571743fe0b877ce9767053cf7d  compute_same_name_shared.c
b56c917cf04d94b728220f71a9149761b6537dafa4ff8a7b3ef1697f137fca3c  module_b_shared.spvasm
11d112e67860f1ddaf8c1d64f409abad61273b2dc9a1cbdd767901ccc80fee40  module_b.spv
481f366e203900498fd675f1f15e3f3f992d6bb18bdc7046e78bf3293e3ea1ae  compute_entry_spirv.h
783b095797ab91f64b2e5f76a67b991f78a9880858a1a94d9bb15560dc734419  compute_same_name_shape.c
SUM
)
echo "MSD_BASE_IDENTITY_PASS source=11 generated=10 reference_run=47157626184"
mv "$tmp/compute_entry_spirv.h" "$tmp/compute_entry_base_spirv.h"
for module in a b; do
  stem="$tmp/module_$module"_count
  spirv-as --target-env vulkan1.0 "$stem.spvasm" -o "$stem.spv"
  spirv-val --target-env vulkan1.0 "$stem.spv"
  spirv-dis "$stem.spv" -o "evidence/mse-count-$module.spvasm"
  ! cmp -s "$tmp/module_$module.spv" "$stem.spv"
done
python3 -B qa/compute_same_name_count_validate.py reflect evidence/mse-count-a.spvasm evidence/mse-count-b.spvasm
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1])
with (p/"compute_entry_spirv.h").open("w") as f:
    f.write("#include <stdint.h>\n")
    for name in ("a","b"):
        data=(p/f"module_{name}_count.spv").read_bytes()
        assert len(data)>=20 and len(data)%4==0
        w=struct.unpack("<"+"I"*(len(data)//4),data)
        assert w[0]==0x07230203
        f.write("static const uint32_t entry_"+name+"_spv[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
(cd "$tmp"; sha256sum -c <<'SUM'
a06d3d46e19c46ee0f596cab63941ea97f977538bd4ad12a9c6521c68fddd9e2  compute_same_name_count.c
4ded37ebe22962a277f8300479914048c405e76ebae956c3dc89e96b20ce8d6c  module_a_count.spvasm
98dc9792bcb6445c4c527b9f7db1ab206e75ad34d881394eccad5aabb2236cfd  module_b_count.spvasm
46792a127a26de72870c897d070d6a33b47eb4ce0977dc28fd82fe171de0b7bb  module_a_count.spv
a2daec6eaf038e79deabc04efe78aef8bc290886ba37da0d5bafec1ba5ab929a  module_b_count.spv
69eccb9cd3435f4a047b83ff0f9f5fc41510023259049d902eb0d75906df48e7  compute_entry_spirv.h
SUM
)
echo "MSE_BASE_IDENTITY_PASS instrumented_generated=6 reference_run=47159772795"
mv "$tmp/compute_entry_spirv.h" "$tmp/compute_entry_count_spirv.h"
for module in a b; do
  stem="$tmp/module_$module"_axis
  spirv-as --target-env vulkan1.0 "$stem.spvasm" -o "$stem.spv"
  spirv-val --target-env vulkan1.0 "$stem.spv"
  spirv-dis "$stem.spv" -o "evidence/mse-axis-$module.spvasm"
  ! cmp -s "$tmp/module_$module.spv" "$stem.spv"
done
python3 -B qa/compute_same_name_axis_validate.py reflect evidence/mse-axis-a.spvasm evidence/mse-axis-b.spvasm
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1])
with (p/"compute_entry_spirv.h").open("w") as f:
    f.write("#include <stdint.h>\n")
    for name in ("a","b"):
        data=(p/f"module_{name}_axis.spv").read_bytes()
        assert len(data)>=20 and len(data)%4==0
        w=struct.unpack("<"+"I"*(len(data)//4),data)
        assert w[0]==0x07230203
        f.write("static const uint32_t entry_"+name+"_spv[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
(cd "$tmp"; sha256sum -c <<'SUM'
b803978acd9244c5b435e4e414dbf03f19699ed955629b754553674bccc83228  compute_same_name_axis.c
b2ae1879ad1b8a8637fa11ef16579277c6a60a862b22ffd7e95630a88a54e4de  module_a_axis.spvasm
f6c09499227f7d3ed44fcb09ffab5b3c3013ba4d3c555b0d9c5aba9f1f0a7a95  module_b_axis.spvasm
e7625b20bfbc91a57ee0178d238dc9e7ceacb941adc0f4b601988615155a7ba6  module_a_axis.spv
6c0e4d0ae69591e42ed36881f6ea6a01472c9d4b70004e40367df6ed909d5c9a  module_b_axis.spv
SUM
)
echo "MSF_BASE_IDENTITY_PASS generated=5 reference_run=47161460923"
python3 -B qa/compute_same_name_metadata.py "$tmp"
for variant in stripped renamed; do
  for module in a b; do
    stem="$tmp/module_$module"_"$variant"
    spirv-val --target-env vulkan1.0 "$stem.spv"
    spirv-dis "$stem.spv" -o "evidence/msf-$variant-$module.spvasm"
  done
done
python3 -B qa/compute_same_name_remap.py "$tmp"
for module in a b; do
  stem="$tmp/module_$module"_remapped
  spirv-val --target-env vulkan1.0 "$stem.spv"
  spirv-dis "$stem.spv" -o "evidence/msg-$module-remapped.spvasm"
done
ndk=27.2.12479018
cc="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin/x86_64-linux-android24-clang"
if [[ ! -x "$cc" ]]; then bash qa/sdkmanager_retry.sh evidence/sdk-ndk "ndk;$ndk"; fi
test -x "$cc"
sha256sum qa/compute_same_name_remap.py qa/compute_same_name_remap_validate.py qa/compute_same_name_remap.sh "$tmp/compute_same_name_remap.c" "$tmp"/module_*_stripped.spv "$tmp"/module_*_remapped.spv | tee evidence/msg-sha256.txt
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1])
with (p/"compute_entry_spirv.h").open("w") as f:
    f.write("#include <stdint.h>\n")
    for name in ("a","b"):
        data=(p/f"module_{name}_remapped.spv").read_bytes()
        assert len(data)>=20 and len(data)%4==0
        w=struct.unpack("<"+"I"*(len(data)//4),data)
        assert w[0]==0x07230203
        f.write("static const uint32_t entry_"+name+"_spv[]={"+",".join(f"0x{x:08x}u" for x in w)+"};\n")
PY
for wrong in 0 1; do
  phase="compile-$wrong"
  "$cc" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -DQA_WRONG="$wrong" -I "$tmp" "$tmp/compute_same_name_remap.c" -lvulkan -o "$tmp/msg-$wrong"
  readelf -h "$tmp/msg-$wrong" > "evidence/msg-$wrong-elf.txt"
  grep -Fq 'Advanced Micro Devices X86-64' "evidence/msg-$wrong-elf.txt"
done
! cmp -s "$tmp/msg-0" "$tmp/msg-1"
sha256sum "$tmp/compute_entry_spirv.h" "$tmp/msg-0" "$tmp/msg-1" | tee -a evidence/msg-sha256.txt
for variant in correct wrong restored; do
  wrong=0
  if [[ "$variant" == wrong ]]; then wrong=1; fi
  phase="guest-$variant"
  remote="/data/local/tmp/raft-qa-msg-$variant"
  adb push "$tmp/msg-$wrong" "$remote"
  adb shell chmod 700 "$remote"
  expected=$(sha256sum "$tmp/msg-$wrong" | cut -d ' ' -f1)
  actual=$(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1)
  printf 'variant=%s\nhost=%s\nguest=%s\n' "$variant" "$expected" "$actual" | tee "evidence/msg-$variant-executable.txt"
  [[ "$expected" == "$actual" ]]
  timeout -k 5s 120s adb shell "$remote" 2>&1 | tr -d '\r' | tee "evidence/msg-$variant-runtime.txt"
  adb shell rm -f "$remote"
done
phase=validation
python3 -B qa/compute_same_name_remap_validate.py "$mode" evidence qa/evidence/compute_same_name_axis_47161460923.json
echo "MSG_JOB_PASS host=x86_64 guest=x86_64 backend=$mode admission=false game=false phone=false"
phase=passed
