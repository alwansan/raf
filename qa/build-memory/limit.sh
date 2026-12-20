#!/usr/bin/env bash
# Only the full player container mounts this workspace and has a 13 GiB RAM cap.
set -euo pipefail
workspace=$(realpath "$1")
receipt=$2
for ((attempt=0; attempt<600; attempt++)); do
  for cid in $(docker ps -q --no-trunc); do
    meta=$(docker inspect --format '{{.HostConfig.Memory}} {{.Config.WorkingDir}} {{range .Mounts}}{{if eq .Destination "/github/workspace"}}{{.Source}}{{end}}{{end}}' "$cid" 2>/dev/null) || continue
    [[ "$meta" == "13958643712 /github/workspace $workspace" ]] || continue
    docker update --memory-swap 33g "$cid" >/dev/null
    limits=$(docker inspect --format '{{.HostConfig.Memory}} {{.HostConfig.MemorySwap}}' "$cid")
    [[ "$limits" == "13958643712 35433480192" ]]
    printf 'RAFT_UNITY_BUDGET ram_gib=13 swap_limit_gib=20\n' > "$receipt"
    exit 0
  done
  sleep 2
done
exit 1
