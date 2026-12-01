#!/bin/bash
# Same public Jammy environment for each arm. No capture or private game files.
set -euo pipefail
ulimit -c 0
export VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.x86_64.json
test -s "$VK_ICD_FILENAMES"
test -s /opt/gt-layer/libgt_fire34_draw.so
test -s /opt/gt-layer/VkLayer_GT_fire34_draw.json
export XDG_RUNTIME_DIR="$(mktemp -d)"
chmod 0700 "$XDG_RUNTIME_DIR"
scratch="$(mktemp -d)"
trap 'rm -rf "$scratch" "$XDG_RUNTIME_DIR"' EXIT
unset GT_LIVE_CAPTURE_DIR VK_INSTANCE_LAYERS VK_LAYER_PATH
ldd /opt/gt-layer/libgt_fire34_draw.so > "$scratch/ldd"
if grep -q 'not found' "$scratch/ldd"; then
    echo 'GT_FIRE34_LOADER_COMPAT=INCONCLUSIVE missing_layer_dependency=true'
    exit 2
fi
declare -A rc healthy
run_arm() {
    local arm="$1" kind="$2" log="$scratch/$1-$2.log" code marker=none cpu=false
    local -a command
    if [[ "$kind" == minimal ]]; then command=(/opt/gt-loader-probe); else command=(xvfb-run -a vulkaninfo --summary); fi
    if [[ "$arm" == observed_layer ]]; then
        command=(env VK_LAYER_PATH=/opt/gt-layer:/usr/share/vulkan/explicit_layer.d:/etc/vulkan/explicit_layer.d VK_INSTANCE_LAYERS=VK_LAYER_GT_fire34_draw_observer "${command[@]}")
    else
        command=(env -u VK_INSTANCE_LAYERS -u VK_LAYER_PATH "${command[@]}")
    fi
    if timeout 60s "${command[@]}" > "$log" 2>&1; then code=0; else code=$?; fi
    if [[ "$kind" == minimal ]]; then
        marker="$(grep -E '^GT_PROBE_PHASE=(create_instance|physical_device_count|physical_device_list|properties|properties2|features2|device_extension_count|device_extension_list|queue_family_count|queue_family_list|destroy_instance|complete)$' "$log" | tail -n 1 || true)"
        marker="${marker#GT_PROBE_PHASE=}"; marker="${marker:-none}"
        if grep -qx 'GT_PROBE_CPU=1' "$log"; then cpu=true; fi
    else
        if grep -Eiq 'deviceName[[:space:]]*=[[:space:]]*llvmpipe' "$log"; then cpu=true; fi
    fi
    local k="$arm:$kind"
    rc[$k]="$code"; healthy[$k]=false
    if [[ "$code" == 0 && "$cpu" == true && ( "$kind" == summary || "$marker" == complete ) ]]; then healthy[$k]=true; fi
    printf 'GT_FIRE34_LOADER_ARM arm=%s command=%s exit=%s healthy=%s last_authored_phase=%s\n' "$arm" "$kind" "$code" "${healthy[$k]}" "$marker"
}
run_arm baseline minimal
run_arm baseline summary
run_arm observed_layer minimal
run_arm observed_layer summary
status=INCONCLUSIVE_BASELINE
if [[ "${healthy[baseline:minimal]}" == true && "${healthy[baseline:summary]}" == true ]]; then
    if [[ "${healthy[observed_layer:minimal]}" == true && "${healthy[observed_layer:summary]}" == true ]]; then
        status=OBSERVED_NO_LAYER_FAILURE
    elif [[ "${rc[observed_layer:minimal]}" == 139 || "${rc[observed_layer:summary]}" == 139 ]]; then
        status=OBSERVED_LAYER_ONLY_EXIT139
    else
        status=OBSERVED_LAYER_ONLY_FAILURE
    fi
fi
printf 'GT_FIRE34_LOADER_COMPAT status=%s public_jammy_only=true unity_executed=false original_source_acquired=false cause_proven=false black_fire_restored=false XAPK=false\n' "$status"
[[ "$status" != INCONCLUSIVE_BASELINE ]]
