"""Exercise the production heredoc without allocating swap or starting Docker."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

here = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
    real = Path(tmp) / "client"
    real.write_text('#!/bin/bash\nprintf "%s\\n" "$@"\nsleep 1\nexit 17\n')
    real.chmod(0o700)
    source = (here / "reserve.sh").read_text()
    generator = source[source.index("printf '#!/"):source.index('echo "$dir"')]
    env = dict(os.environ, dir=tmp, real=str(real), combined="32",
               GITHUB_WORKSPACE=str(here.parents[1]))
    subprocess.run(["bash", "-eu", "-c", generator], env=env, check=True)

    def run(args, target=False):
        p = subprocess.run([tmp+"/docker", *args], env=env, timeout=5,
                           capture_output=True, text=True)
        assert p.returncode == 17
        if not target:
            assert not p.stderr and p.stdout.splitlines() == args
            return
        assert p.stdout.splitlines() == ["run", "--memory-swap=32g", *args[1:]]
        policy, sample = p.stderr.splitlines()
        assert policy == "RAFT_MEMORY_POLICY ram_gib=13 combined_gib=32"
        assert sample.startswith("RAFT_HOST_HEALTH ")
        values = json.loads(sample.split(" ", 1)[1])
        assert "MemAvailable_mib" in values
        assert set(values) <= {"MemAvailable_mib", "SwapFree_mib", "root_free_mib",
                               "cpu_stall_pct_60s", "io_stall_pct_60s", "memory_stall_pct_60s"}
        assert all(type(v) in (int, float) and v >= 0 for v in values.values())

    args = ["run", "--memory=13g", "--volume", "/private path:/entrypoint.sh:z", "image"]
    run(args, True)
    run(args + ["--memory-swap=25g"])
    run(["run", "--memory=13g", "image"])
    run(["inspect", "image"])
print("RAFT_WRAPPER_PASS")
