#!/usr/bin/env bash
set -euo pipefail
[[ "$GITHUB_REPOSITORY" == alwansan/raf && "$GITHUB_REF" == refs/heads/qa/android-emulator ]]
abi=x86_64
[[ $(uname -m) == x86_64 ]]
mode="${COMPUTE_MODE:?}"
[[ "$mode" == x86_64 || "$mode" == translated-arm64 ]]
kind="${COMPUTE_KIND:-storage}"
[[ "$kind" == storage || "$kind" == fft || "$kind" == fft-sample || "$kind" == fft-raster || "$kind" == fft-blend ]]
prefix=rgba
shader=qa/compute
compile_flags=()
if [[ "$kind" == fft || "$kind" == fft-sample || "$kind" == fft-raster || "$kind" == fft-blend ]]; then
  prefix=rg
  shader=qa/fft_gpu
  compile_flags=(-DQA_COMPLEX_FFT)
fi
if [[ "$kind" == fft-sample || "$kind" == fft-raster || "$kind" == fft-blend ]]; then compile_flags+=(-DQA_FFT_SAMPLE); fi
if [[ "$kind" == fft-raster || "$kind" == fft-blend ]]; then compile_flags+=(-DQA_FFT_RASTER); fi
if [[ "$kind" == fft-blend ]]; then compile_flags+=(-DQA_FFT_BLEND); fi
mkdir -p evidence
tmp=$(mktemp -d)
phase=setup
cleanup(){
  rc=$?
  echo "COMPUTE_JOB_EXIT phase=$phase rc=$rc"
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
    # An empty/stale package index previously returned update rc=0 but
    # could not resolve libpulse0. Keep the dependency gate strict.
    installed=0
    for attempt in 1 2 3; do
      echo "COMPUTE_APT_ATTEMPT=$attempt package=libpulse0"
      if timeout -k 5s 120s sudo apt-get -o APT::Update::Error-Mode=any -o Acquire::Retries=2 -o Acquire::http::Timeout=20 -o Acquire::https::Timeout=20 update 2>&1 | tee "evidence/libpulse-apt-update-$attempt.txt"; then
        apt-cache policy libpulse0 | tee "evidence/libpulse-apt-policy-$attempt.txt"
        if timeout -k 5s 120s sudo apt-get -o Acquire::Retries=2 -o Acquire::http::Timeout=20 -o Acquire::https::Timeout=20 install -y --no-install-recommends libpulse0 2>&1 | tee "evidence/libpulse-apt-install-$attempt.txt"; then
          installed=1
          break
        fi
      fi
      if (( attempt < 3 )); then sleep "$((attempt*5))"; fi
    done
    if (( installed != 1 )); then
      echo "COMPUTE_APT_FAIL package=libpulse0 attempts=3"
      exit 100
    fi
    echo "COMPUTE_APT_PASS package=libpulse0 attempt=$attempt"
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
glslangValidator --version
if [[ "$kind" == fft || "$kind" == fft-sample || "$kind" == fft-raster || "$kind" == fft-blend ]]; then
  python3 qa/fft_reference.py --output evidence/fft-reference.json
  python3 qa/fft_bind_reference.py evidence/fft-reference.json "$tmp"
  sha256sum evidence/fft-reference.json "$tmp/fft_expected.h" "$tmp/fft_input.glsl" | tee evidence/fft-binding.txt
fi
for f in 32 16; do
  for p in first second; do
    glslangValidator -V --target-env vulkan1.0 -S comp "-DFMT=${prefix}${f}f" -I"$tmp" -o "$tmp/$p$f.spv" "${shader}_$p.comp"
    spirv-val --target-env vulkan1.0 "$tmp/$p$f.spv"
  done
done
python3 qa/embed_compute_spirv.py "$tmp/compute_spirv.h" "$tmp/first32.spv" "$tmp/second32.spv" "$tmp/first16.spv" "$tmp/second16.spv"
sha256sum "${shader}_first.comp" "${shader}_second.comp" "$tmp/"*.spv "$tmp/compute_spirv.h" | tee evidence/compute-shaders.txt
if [[ "$kind" == fft-sample || "$kind" == fft-raster || "$kind" == fft-blend ]]; then
  for f in 32 16; do
    glslangValidator -V --target-env vulkan1.0 -S comp "-DFMT=rg${f}f" -o "$tmp/sample$f.spv" qa/fft_sample.comp
    spirv-val --target-env vulkan1.0 "$tmp/sample$f.spv"
  done
  python3 qa/fft_sample_reference.py evidence/fft-reference.json "$tmp/sample32.spv" "$tmp/sample16.spv" "$tmp/fft_sample_spirv.h" | tee evidence/fft-sample-reference.txt
  sha256sum qa/fft_sample.comp qa/fft_sample_stage.h qa/fft_sample_reference.py "$tmp/sample32.spv" "$tmp/sample16.spv" "$tmp/fft_sample_spirv.h" | tee -a evidence/compute-shaders.txt
fi
if [[ "$kind" == fft-raster || "$kind" == fft-blend ]]; then
  fragment=qa/fft_raster.frag
  if [[ "$kind" == fft-blend ]]; then fragment=qa/fft_blend.frag; fi
  glslangValidator -V --target-env vulkan1.0 -S vert -o "$tmp/raster.vert.spv" qa/probe.vert
  glslangValidator -V --target-env vulkan1.0 -S frag -o "$tmp/raster.frag.spv" "$fragment"
  spirv-val --target-env vulkan1.0 "$tmp/raster.vert.spv"
  spirv-val --target-env vulkan1.0 "$tmp/raster.frag.spv"
  python3 qa/embed_spirv.py "$tmp/fft_raster_spirv.h" "$tmp/raster.vert.spv" "$tmp/raster.frag.spv"
  sha256sum qa/probe.vert "$fragment" qa/fft_raster_stage.h "$tmp/raster.vert.spv" "$tmp/raster.frag.spv" "$tmp/fft_raster_spirv.h" | tee -a evidence/compute-shaders.txt
fi
ndk=27.2.12479018
tool="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin"
if [[ ! -x "$tool/x86_64-linux-android24-clang" ]]; then sdkmanager "ndk;$ndk"; fi
if [[ "$mode" == x86_64 ]]; then
  phase=x86-compute
  "$tool/x86_64-linux-android24-clang" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie -I "$tmp" "${compile_flags[@]}" qa/compute_probe.c -lvulkan -lm -o "$tmp/compute"
  readelf -h "$tmp/compute" | tee evidence/compute-elf.txt
  grep -Fq 'Advanced Micro Devices X86-64' evidence/compute-elf.txt
  remote=/data/local/tmp/raft-qa-compute
  adb push "$tmp/compute" "$remote"
  adb shell chmod 700 "$remote"
  [[ $(sha256sum "$tmp/compute" | cut -d ' ' -f1) == $(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1) ]]
  timeout -k 5s 120s adb shell "$remote" 2>&1 | tee evidence/compute-runtime.txt
  adb shell rm -f "$remote"
else
  phase=translated-arm64-compute
  adb shell getprop ro.product.cpu.abilist | tr -d '\r' | grep -E '(^|,)arm64-v8a(,|$)'
  bridge=$(adb shell getprop ro.dalvik.vm.native.bridge | tr -d '\r')
  [[ -n "$bridge" && "$bridge" != 0 ]]
  echo "COMPUTE_NATIVE_BRIDGE=$bridge"
  mkdir -p "$tmp/apk/lib/arm64-v8a" "$tmp/classes" "$tmp/dex"
  "$tool/aarch64-linux-android24-clang" -std=c11 -Wall -Wextra -Werror -O2 -fPIC -shared -DRAFT_ANDROID_JNI_LOG -I "$tmp" "${compile_flags[@]}" qa/arm_probe.c qa/compute_probe.c -lvulkan -llog -lm -o "$tmp/apk/lib/arm64-v8a/libraftarmprobe.so"
  readelf -h "$tmp/apk/lib/arm64-v8a/libraftarmprobe.so" | tee evidence/compute-elf.txt
  grep -E 'Machine: *AArch64' evidence/compute-elf.txt
  bt="$root/build-tools/35.0.0"
  jar="$root/platforms/android-35/android.jar"
  javac --release 8 -cp "$jar" -d "$tmp/classes" qa/compute/ArmProbe.java
  "$bt/d8" --min-api 24 --lib "$jar" --output "$tmp/dex" "$tmp/classes/org/raft/qa/armfixture/ArmProbe.class"
  "$bt/aapt2" link -o "$tmp/unsigned.apk" -I "$jar" --manifest qa/ArmManifest.xml
  cp "$tmp/dex/classes.dex" "$tmp/apk/classes.dex"
  (cd "$tmp/apk"; zip -q "$tmp/unsigned.apk" classes.dex lib/arm64-v8a/libraftarmprobe.so)
  "$bt/zipalign" -f 4 "$tmp/unsigned.apk" "$tmp/aligned.apk"
  keytool -genkeypair -keystore "$tmp/fixture.jks" -storepass android -keypass android -alias fixture -keyalg RSA -keysize 2048 -validity 30 -dname 'CN=Ephemeral QA Compute Fixture' >/dev/null 2>&1
  "$bt/apksigner" sign --ks "$tmp/fixture.jks" --ks-pass pass:android --out "$tmp/fixture.apk" "$tmp/aligned.apk"
  "$bt/apksigner" verify "$tmp/fixture.apk"
  sha256sum "$tmp/fixture.apk" "$tmp/apk/lib/arm64-v8a/libraftarmprobe.so" | tee evidence/compute-abi-hashes.txt
  [[ $(unzip -Z1 "$tmp/fixture.apk" | grep -E '^lib/.*\.so$') == lib/arm64-v8a/libraftarmprobe.so ]]
  adb install --abi arm64-v8a "$tmp/fixture.apk" | tr -d '\r' | tee evidence/compute-install.txt
  grep -Fx Success evidence/compute-install.txt
  adb shell dumpsys package org.raft.qa.armfixture | grep -E 'primaryCpuAbi=|secondaryCpuAbi=' | tee evidence/compute-package-abi.txt
  grep -Eq 'primaryCpuAbi=arm64-v8a([[:space:]]|$)' evidence/compute-package-abi.txt
  adb logcat -c
  adb shell am start -W -n org.raft.qa.armfixture/.ArmProbe | tee evidence/compute-launch.txt
  grep -qi '^Status: ok' evidence/compute-launch.txt
  for i in {1..90}; do
    adb logcat -d -s RaftQaCompute:I RaftQaArmCompute:I AndroidRuntime:E > evidence/compute-runtime.txt
    if grep -Fq 'ARM64_COMPUTE_FAIL' evidence/compute-runtime.txt; then cat evidence/compute-runtime.txt; exit 2; fi
    if grep -Fq 'ARM64_COMPUTE_JNI_PASS' evidence/compute-runtime.txt; then break; fi
    sleep 1
  done
  cat evidence/compute-runtime.txt
  grep -Fq 'ARM64_COMPUTE_JNI_PASS' evidence/compute-runtime.txt
  adb uninstall org.raft.qa.armfixture
fi
grep -Fq "COMPUTE_FORMAT_PASS format=${prefix}32f first_pixels=16 second_pixels=16 control_pixels=16 sentinel=1" evidence/compute-runtime.txt
if grep -Fq "COMPUTE_FORMAT_PASS format=${prefix}16f first_pixels=16 second_pixels=16 control_pixels=16 sentinel=1" evidence/compute-runtime.txt; then
  echo "COMPUTE_OPTIONAL_FORMAT=${prefix}16f result=passed"
else
  grep -Fq "COMPUTE_FORMAT_UNSUPPORTED format=${prefix}16f" evidence/compute-runtime.txt
  echo "COMPUTE_OPTIONAL_FORMAT=${prefix}16f result=unsupported"
fi
grep -Fq "COMPUTE_PROBE_COMPLETE mandatory_${prefix}32f=true optional_${prefix}16f_reported=true" evidence/compute-runtime.txt
if [[ "$kind" == fft-sample || "$kind" == fft-raster || "$kind" == fft-blend ]]; then
  grep -Fq 'FFT_SAMPLE_PASS format=rg32f normal_pixels=16 control_pixels=16 propagated_sentinel=4' evidence/compute-runtime.txt
  if grep -Fq 'COMPUTE_FORMAT_PASS format=rg16f' evidence/compute-runtime.txt; then
    grep -Fq 'FFT_SAMPLE_PASS format=rg16f normal_pixels=16 control_pixels=16 propagated_sentinel=4' evidence/compute-runtime.txt
  fi
fi
if [[ "$kind" == fft-raster ]]; then
  grep -Fq 'FFT_RASTER_PASS source=rg32f attachment=rgba32f drawn_pixels=16 control_pixels=16 no_draw_pixels=16 propagated_sentinel=4' evidence/compute-runtime.txt
  if grep -Fq 'COMPUTE_FORMAT_PASS format=rg16f' evidence/compute-runtime.txt; then
    grep -Fq 'FFT_RASTER_PASS source=rg16f attachment=rgba32f drawn_pixels=16 control_pixels=16 no_draw_pixels=16 propagated_sentinel=4' evidence/compute-runtime.txt
  fi
fi
if [[ "$kind" == fft-blend ]]; then
  grep -Fq 'FFT_BLEND_PASS source=rg32f attachment=rgba32f blended_pixels=16 control_pixels=16 no_draw_rejected=12 blend_disabled_rejected=12 propagated_sentinel=4' evidence/compute-runtime.txt
  if grep -Fq 'COMPUTE_FORMAT_PASS format=rg16f' evidence/compute-runtime.txt; then
    grep -Fq 'FFT_BLEND_PASS source=rg16f attachment=rgba32f blended_pixels=16 control_pixels=16 no_draw_rejected=12 blend_disabled_rejected=12 propagated_sentinel=4' evidence/compute-runtime.txt
  fi
fi
echo "COMPUTE_JOB_PASS mode=$mode kind=$kind host=x86_64 guest=x86_64 game=false phone=false"
phase=passed
