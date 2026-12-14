#!/usr/bin/env python3
"""Exercise the exact production heartbeat and wrapper using only synthetic files."""
import pathlib
import re
import subprocess
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
BASE = HERE.parent / "receiver-original" / "private_native_editor.sh"
WRAPPER = HERE / "private_native_editor_heartbeat.sh"
MONITOR = HERE / "private_editor_heartbeat.sh"
RUN = "123456789-1"
TOKEN = "PRIVATE_SYNTHETIC_SENTINEL_NEVER_EMIT"
old = BASE.read_text()
new = WRAPPER.read_text()
begin = new.index("monitor=/opt/gt-private-bin/private_editor_heartbeat.sh\n")
end = new.index("set +e\n", begin)
stop = "stop_monitor\ntrap - EXIT\n"
assert new.count(stop) == 1
assert (new[:begin] + new[end:]).replace(stop, "", 1) == old
for script in (WRAPPER, MONITOR):
    subprocess.run(["bash", "-n", str(script)], check=True)

def run_case(root, code):
    case = root / str(code)
    case.mkdir()
    private = case / "private"
    private.mkdir()
    (private / "run-id").write_text(RUN + "\n")
    for flag in ("component-route-opt-in", "touch-route-opt-in",
                 "menu-progression-opt-in", "pointer-dispatch-opt-in", "receiver-entry-opt-in"):
        (private / flag).write_text(RUN + "\n")
    for name in ("installed.json", "packet.json"):
        (private / name).write_text("{}\n")
    monitor = case / "monitor"
    monitor.write_text(MONITOR.read_text())
    monitor.chmod(0o700)
    real = case / "real"
    real.write_text("""#!/usr/bin/env bash
set -eu
test "$RAFT_INDEPENDENT_PROOF_RUN" = '123456789-1'
test "$RAFT_INDEPENDENT_PROOF_COMPONENT_ROUTE" = 1
test "$RAFT_INDEPENDENT_PROOF_TOUCH_ROUTE" = 1
test "$RAFT_INDEPENDENT_PROOF_MENU_PROGRESSION" = 1
test "$RAFT_INDEPENDENT_PROOF_POINTER_DISPATCH" = 1
test "$RAFT_INDEPENDENT_PROOF_RECEIVER_ENTRY" = 1
while (( $# )); do
    if [[ "$1" == -logFile ]]; then
        log="$2"
        shift
    fi
    shift
done
printf '%s\\n' 'PRIVATE_SYNTHETIC_SENTINEL_NEVER_EMIT' 'RAFT_PROOF_GATE_POSTBUILD run=999-9' 'RAFT_PROOF_GATE_PREBUILD run=123456789-1' 'error CS1234' 'Out of memory' 'No space left on device' 'Start importing' > "$log"
printf '%s\\n' 'PRIVATE_SYNTHETIC_SENTINEL_NEVER_EMIT'
sleep 3
exit """ + str(code) + "\n")
    real.chmod(0o700)
    pointer = case / "real-path"
    pointer.write_text(str(real) + "\n")
    wrapper = case / "wrapper.sh"
    script = new
    for a, b in (("/opt/gt-real-unity-editor", str(pointer)),
                 ("/github/workspace/proof-native-private", str(private)),
                 ("/opt/gt-private-bin/private_editor_heartbeat.sh", str(monitor)),
                 ('"$$" 60 &', '"$$" 1 &')):
        assert script.count(a) == 1
        script = script.replace(a, b, 1)
    wrapper.write_text(script)
    cmd = ["bash", str(wrapper), "-executeMethod",
           "RaftIndependentProof.RaftProofBuildEntry.Build",
           "-logFile", "/dev/stdout", "-gtMipRunId", RUN]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=12)
    assert p.returncode == code
    assert (private / "editor-exit-code").read_text().strip() == str(code)
    assert (private / "editor-entered").read_text().strip() == RUN
    assert TOKEN in (private / "editor.log").read_text()
    assert TOKEN in (private / "editor-stdout.log").read_text()
    assert TOKEN not in p.stdout + p.stderr and str(case) not in p.stdout + p.stderr
    assert not p.stderr.strip()
    rows = p.stdout.splitlines()
    assert len(rows) >= 2
    fields = ("run seq elapsed_seconds highest_checkpoint_seen editor_bytes stdout_bytes "
              "disk_free_kib memory_source memory_bytes memory_limit_bytes swap_bytes "
              "cgroup_oom cgroup_oom_kill compiler_signal disk_signal memory_signal import_signal").split()
    phases = ("NONE ENTRY VULKAN_SET OWNER_INPUT_VALIDATED BUILDER_CALL SDK_REWRITE_PLANNED "
              "PREPARE_BEGIN OWNER_OUTPUT_VALIDATED PLAN_VALIDATED ASSETS_VALIDATED SCENE_OPEN "
              "RENDERERS_ENUMERATED ANCHORS_VALIDATED BINDING_VALIDATED SCENE_VALIDATED "
              "SCENE_RESTORED PREBUILD PREPROCESS_VALIDATED BUILD_COPY_TARGET POSTBUILD").split()
    highest = []
    good = False
    for i, line in enumerate(rows, 1):
        tokens = line.split()
        assert tokens[0] == "RAFT_PRIVATE_EDITOR_HEARTBEAT"
        values = dict(x.split("=", 1) for x in tokens[1:])
        assert list(values) == fields and values["run"] == RUN and values["seq"] == str(i)
        assert values["highest_checkpoint_seen"] in phases
        highest.append(phases.index(values["highest_checkpoint_seen"]))
        assert values["memory_source"] in ("v1", "v2", "unavailable")
        for key in ("elapsed_seconds", "editor_bytes", "stdout_bytes", "disk_free_kib", "memory_bytes",
                    "memory_limit_bytes", "swap_bytes", "cgroup_oom", "cgroup_oom_kill"):
            assert re.fullmatch(r"-1|[0-9]{1,18}", values[key])
        for key in ("compiler_signal", "disk_signal", "memory_signal", "import_signal"):
            assert values[key] in ("true", "false")
        good |= (values["highest_checkpoint_seen"] == "PREBUILD"
                 and all(values[k] == "true" for k in ("compiler_signal", "disk_signal", "memory_signal", "import_signal")))
    assert good and highest == sorted(highest) and max(highest) == phases.index("PREBUILD")
    bad = subprocess.run(cmd[:-1] + ["999-9"], capture_output=True, text=True, timeout=5)
    assert bad.returncode != 0 and "RAFT_PRIVATE_EDITOR_HEARTBEAT" not in bad.stdout
    assert (private / "editor-exit-code").read_text().strip() == str(code)

with tempfile.TemporaryDirectory(prefix="heartbeat-fixture-") as d:
    for code in (0, 37):
        run_case(pathlib.Path(d), code)
print("RAFT_PRIVATE_HEARTBEAT_SELFTEST cases=2 exit_codes_preserved=true wrong_run_refused=true bounded_signals=true raw_logs_private=true")
