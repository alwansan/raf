#!/usr/bin/env bash
# Invoked only after the same x86 AVD has booted. No game checkout or input.
set -euo pipefail
root=$1; tmp=$2; out=$3
mkdir -p "$tmp/water-compute"
work="$tmp/water-compute"
if ! command -v glslangValidator >/dev/null || ! command -v spirv-val >/dev/null; then
  sudo apt-get update -qq
  sudo apt-get install -y --no-install-recommends glslang-tools spirv-tools
fi
python3 qa/fft_reference.py --output "$out/fft-reference.json"
python3 qa/fft_bind_reference.py "$out/fft-reference.json" "$work"
for fmt in 32 16; do
  for stage in first second; do
    glslangValidator -V --target-env vulkan1.0 -S comp "-DFMT=rg${fmt}f" -I"$work" \
      -o "$work/$stage$fmt.spv" "qa/fft_gpu_$stage.comp"
    spirv-val --target-env vulkan1.0 "$work/$stage$fmt.spv"
  done
done
python3 qa/embed_compute_spirv.py "$work/compute_spirv.h" "$work/first32.spv" "$work/second32.spv" "$work/first16.spv" "$work/second16.spv"
# Derive a temporary, source-pinned instrumentation copy only. The inherited
# probe is unmodified in Git. Export actual bytes before unmapping, never expectations.
python3 - "$work/compute_visual.c" <<'PY'
import pathlib,sys
src=pathlib.Path("qa/compute_probe.c").read_text()
anchor="    vkUnmapMemory(d,mem);vkDestroyFence(d,fence,NULL);"
assert src.count(anchor)==1
insert='''    if(!fp16 && !bad_a && !bad_b && !bad_control && rejected==1) {
        for(int which=0;which<2;which++){
            printf("FFT_VISUAL kind=%s",which?"sentinel":"normal");
            for(int j=0;j<32;j++)printf(" %.9g",(double)scalar(p+(which?512:256),j,0));
            printf("\\n");
        }
    }
'''
pathlib.Path(sys.argv[1]).write_text(src.replace(anchor,insert+anchor))
PY
ndk=27.2.12479018
tool="$root/ndk/$ndk/toolchains/llvm/prebuilt/linux-x86_64/bin"
if [[ ! -x "$tool/x86_64-linux-android24-clang" ]]; then sdkmanager "ndk;$ndk"; fi
"$tool/x86_64-linux-android24-clang" -std=c11 -Wall -Wextra -Werror -O2 -fPIE -pie \
  -DQA_COMPLEX_FFT -I"$work" "$work/compute_visual.c" -lvulkan -lm -o "$work/compute"
readelf -h "$work/compute" > "$out/compute-elf.txt"
grep -Fq 'Advanced Micro Devices X86-64' "$out/compute-elf.txt"
sha256sum qa/compute_probe.c qa/fft_gpu_first.comp qa/fft_gpu_second.comp qa/fft_reference.py \
 "$work/compute_visual.c" "$work/"*.spv "$work/compute" > "$out/compute-hashes.txt"
remote=/data/local/tmp/raft-visual-water-compute
adb push "$work/compute" "$remote"
adb shell chmod 700 "$remote"
[[ $(sha256sum "$work/compute" | cut -d ' ' -f1) == $(adb shell sha256sum "$remote" | tr -d '\r' | cut -d ' ' -f1) ]]
timeout -k 5s 120s adb shell "$remote" 2>&1 | tee "$out/compute-runtime.txt"
adb shell rm -f "$remote"
