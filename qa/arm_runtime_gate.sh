#!/usr/bin/env bash
# Inspect one logcat snapshot only. 0=complete, 1=incomplete, 2=explicit failure.
arm_runtime_gate() {
  local log="$1" vulkan="$2" shader="$3" marker
  local -a required=('ARM64_JNI_PASS results=17,18') missing=()
  if grep -Fq ARM64_VULKAN_FAIL "$log"; then
    printf 'ARM_GATE_FAIL native_failure\n'
    return 2
  fi
  if [[ "$vulkan" == true ]]; then
    required+=('ARM64_VULKAN_PASS pixels=32' 'VK_DEVICE=' 'VK_FRAME_0_FIRST_RGBA=255,0,0,255' 'VK_FRAME_1_FIRST_RGBA=0,255,0,255' 'VULKAN_TRANSFER_READBACK_PASS pixels=32')
    if [[ "$shader" == true ]]; then
      required+=('VK_FRAME_2_FIRST_RGBA=0,0,255,255' 'VK_SHADER_DRAW_PASS pixels=32 negative_control=16')
    fi
  fi
  for marker in "${required[@]}"; do
    if ! grep -Fq -- "$marker" "$log"; then missing+=("$marker"); fi
  done
  if (( ${#missing[@]} )); then
    printf 'ARM_GATE_PENDING missing=%s\n' "${missing[@]}"
    return 1
  fi
  printf 'ARM_GATE_READY markers=%s\n' "${#required[@]}"
  return 0
}
arm_runtime_gate_selftest() (
  set -euo pipefail
  local tmp expected actual name
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT
  printf '%s\n' 'ARM64_JNI_PASS results=17,18' > "$tmp/jni"
  printf '%s\n' 'ARM64_VULKAN_PASS pixels=32' 'VK_DEVICE=fixture' 'VK_FRAME_0_FIRST_RGBA=255,0,0,255' 'VULKAN_TRANSFER_READBACK_PASS pixels=32' > "$tmp/early"
  cat "$tmp/jni" "$tmp/early" > "$tmp/incomplete"
  cp "$tmp/incomplete" "$tmp/complete"
  printf '%s\n' 'VK_FRAME_1_FIRST_RGBA=0,255,0,255' >> "$tmp/complete"
  cp "$tmp/complete" "$tmp/shader"
  printf '%s\n' 'VK_FRAME_2_FIRST_RGBA=0,0,255,255' 'VK_SHADER_DRAW_PASS pixels=32 negative_control=16' >> "$tmp/shader"
  cp "$tmp/complete" "$tmp/failure"
  printf '%s\n' 'ARM64_VULKAN_FAIL rc=1' >> "$tmp/failure"
  sed 's/VK_FRAME_1_FIRST_RGBA=0,255,0,255/VK_FRAME_1_FIRST_RGBA=255,0,0,255/' "$tmp/complete" > "$tmp/wrong"
  sed '/VULKAN_TRANSFER_READBACK_PASS/d' "$tmp/complete" > "$tmp/no_readback"
  : > "$tmp/empty"
  check() {
    name="$1"; expected="$4"; actual=0
    arm_runtime_gate "$tmp/$name" "$2" "$3" > "$tmp/result" || actual=$?
    [[ "$actual" == "$expected" ]] || { printf 'ARM_GATE_CONTROL_FAIL name=%s expected=%s actual=%s\n' "$name" "$expected" "$actual"; return 1; }
    printf 'ARM_GATE_CONTROL name=%s expected=%s actual=%s\n' "$name" "$expected" "$actual"
  }
  check jni false false 0
  check empty false false 1
  check jni true false 1
  check incomplete true false 1
  check complete true false 0
  check wrong true false 1
  check no_readback true false 1
  check complete true true 1
  check shader true true 0
  check failure true false 2
  check failure false false 2
  # A later snapshot cannot inherit markers from an earlier one.
  check complete true false 0
  check incomplete true false 1
  printf 'ARM_GATE_SELFTEST_PASS controls=13\n'
)
if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  [[ "${1:-}" == --self-test && "$#" == 1 ]] || exit 2
  arm_runtime_gate_selftest
fi
