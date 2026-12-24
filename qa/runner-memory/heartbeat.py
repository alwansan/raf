"""Host counters only, emitted while the private build's Docker client lives."""
import json
import os
from pathlib import Path
import select
import sys


def counters(proc=Path("/proc"), disk="/"):
    values = {}
    try:
        for line in (proc / "meminfo").read_text().splitlines():
            fields = line.split()
            if len(fields) == 3 and fields[0] in ("MemAvailable:", "SwapFree:") and fields[2] == "kB":
                values[fields[0][:-1]+"_mib"] = int(fields[1]) // 1024
    except (OSError, ValueError):
        pass
    for resource in ("cpu", "io", "memory"):
        try:
            for line in (proc / "pressure" / resource).read_text().splitlines():
                parts = line.split()
                if parts and parts[0] == "some":
                    for item in parts[1:]:
                        if item.startswith("avg60="):
                            n = float(item[6:])
                            if 0 <= n <= 100:
                                values[resource+"_stall_pct_60s"] = n
        except (OSError, ValueError):
            pass
    try:
        stat = os.statvfs(disk)
        values["root_free_mib"] = stat.f_bavail * stat.f_frsize // (1024*1024)
    except OSError:
        pass
    return values


def follow(pid):
    if pid != os.getppid():
        return
    parent = os.pidfd_open(pid)
    try:
        poll = select.poll()
        poll.register(parent, select.POLLIN)
        for _ in range(360):
            print("RAFT_HOST_HEALTH", json.dumps(counters(), sort_keys=True), flush=True)
            if poll.poll(60000):
                break
    finally:
        os.close(parent)


if __name__ == "__main__":
    follow(int(sys.argv[1]))
