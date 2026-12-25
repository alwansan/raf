#!/usr/bin/env bash
# Only the final GameCI Android build on a disposable hosted runner.
set -euo pipefail
test "${RUNNER_ENVIRONMENT:-}" = github-hosted
test "${RUNNER_OS:-}" = Linux
test -d /mnt
real=$(command -v docker)
test -x "$real"
dir="$RUNNER_TEMP/raft-builder-bin"
mkdir -m 700 "$dir"
free=$(df -Pk /mnt | awk 'NR==2 {print $4}')
reserve=4194304
if [ "$(stat -c %d /mnt)" = "$(stat -c %d "$GITHUB_WORKSPACE")" ]; then
    reserve=33554432
fi
# Preserve the prior floor; grow only into otherwise unused space.
gib=$(( (free-reserve)/1048576 ))
if ((gib>20)); then gib=20; fi
if ((gib<12)); then
    echo "RAFT_SWAP insufficient disk for safe reserve" >&2
    exit 1
fi
test ! -e /mnt/raft-unity.swap
sudo fallocate -l "${gib}G" /mnt/raft-unity.swap
sudo chmod 600 /mnt/raft-unity.swap
sudo mkswap /mnt/raft-unity.swap
sudo swapon /mnt/raft-unity.swap
# Docker's default combined cap is twice RAM, regardless of host swap.
# Leave at least 1 GiB swap for the host. Do not raise the RAM cap.
combined=$((13+gib-1))
printf '#!/usr/bin/env bash\nset -euo pipefail\nreal=%q\ncombined=%q\n' "$real" "$combined" > "$dir/docker"
cat >> "$dir/docker" <<'SH'
if [[ ${1:-} == run ]]; then
    target=0
    budget=0
    three=0
    pinned=0
    for arg in "$@"; do
        case "$arg" in
          --memory=13g) budget=1 ;;
          --cpus=3) three=1 ;;
          --cpuset-cpus|--cpuset-cpus=*) pinned=1 ;;
          --memory-swap*) exec "$real" "$@" ;;
          *:/entrypoint.sh:z) target=1 ;;
        esac
    done
    if ((target && budget)); then
        shift
        echo "RAFT_MEMORY_POLICY ram_gib=13 combined_gib=$combined" >&2
        # Follow this PID across exec. No Docker arguments or step secrets in the log.
        # A quota alone still permits bursts on all four hosted CPUs.
        # Only narrow affinity on the known four-CPU private build shape.
        if ((three && !pinned)); then
            cpus=$(python3 -c 'import os; a=sorted(os.sched_getaffinity(0)); print(",".join(map(str,a[1:])) if a==[0,1,2,3] else "")')
            if [[ -n "$cpus" ]]; then
                set -- "--cpuset-cpus=$cpus" "$@"
                echo "RAFT_CPU_POLICY build_cpus=3 excluded_cpus=1" >&2
            fi
        fi
        python3 -B "$GITHUB_WORKSPACE/qa/runner-memory/heartbeat.py" "$$" </dev/null >&2 &
        exec "$real" run "--memory-swap=${combined}g" "$@"
    fi
fi
exec "$real" "$@"
SH
chmod 700 "$dir/docker"
echo "$dir" >> "$GITHUB_PATH"
echo "RAFT_SWAP reserved_gib=$gib combined_gib=$combined"
