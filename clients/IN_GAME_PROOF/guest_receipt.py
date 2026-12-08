#!/usr/bin/env python3
"""Source-free classifier for a private adb logcat -v threadtime snapshot.

This deliberately does not admit a GPU draw, target pixel or repair claim.
Only a live, uniquely resolved package PID and exact run-bound Unity markers
can support the callback observation; a launcher command alone cannot.
"""
import argparse
import json
import re
import unittest
from pathlib import Path

LINE = re.compile(r"^\d\d-\d\d\s+\d\d:\d\d:\d\d\.\d+\s+(\d+)\s+\d+\s+[VDIWEFAS]\s+([^:]+):\s*(.*)$")
READY = "RAFT_PROOF_TARGET_OBSERVER_READY"
SUBMISSION = "RAFT_PROOF_TARGET_CAMERA_SUBMISSION"
STABLE = "RAFT_PROOF_TARGET_STABLE_CALLBACKS"
REJECT = "RAFT_PROOF_TARGET_BINDING_REJECTED"
RUN = re.compile(r"[0-9]+-[0-9]+")


def classify(log, run_id, pid_before, pid_after):
    if not RUN.fullmatch(run_id):
        raise ValueError("invalid expected run identity")
    unique_pid = (isinstance(pid_before, int) and not isinstance(pid_before, bool)
                  and pid_before > 0 and type(pid_after) is int and pid_before == pid_after)
    state, ready, submitted, stable, rejected, wrong_run, malformed = 0, 0, 0, 0, 0, 0, 0
    unity_lines, fatal = 0, 0
    for line in log.splitlines():
        m = LINE.fullmatch(line)
        if not m or not unique_pid or int(m[1]) != pid_before:
            continue
        tag, message = m[2].strip(), m[3].strip()
        if re.search(r"\b(?:FATAL EXCEPTION|Fatal signal [0-9]+)\b", message):
            fatal += 1
        if tag != "Unity":
            continue
        unity_lines += 1
        fields = message.split()
        if not fields or fields[0] not in (READY, SUBMISSION, STABLE, REJECT):
            continue
        if len(fields) < 2 or fields[1] != "run=" + run_id:
            wrong_run += 1
            continue
        marker = fields[0]
        if marker == READY and len(fields) == 2:
            ready += 1
            # Re-enable after a completed streak is not a single unbroken observation.
            if state == 0:
                state = 1
            else:
                malformed += 1
        elif marker == SUBMISSION and fields[2:] == ["android=true", "vulkan=true", "exactBindings=true", "cameraGame=true"]:
            submitted += 1
            if state == 1:
                state = 2
            else:
                malformed += 1
        elif marker == STABLE and len(fields) == 8 and re.fullmatch(r"consecutiveFrames=[0-9]+", fields[2]) and fields[3:] == ["exactBindings=true", "fullOriginalScene=true", "actualGameCamera=true", "gpuDrawVerified=false", "pixelProof=false"]:
            stable += 1
            if state == 2 and 30 <= int(fields[2].split("=")[1]) <= 100000:
                state = 3
            else:
                malformed += 1
        elif marker == REJECT and len(fields) == 2:
            rejected += 1
        else:
            malformed += 1
    accepted = bool(unique_pid and state == 3 and ready == submitted == stable == 1
                    and not (rejected or wrong_run or malformed or fatal))
    return dict(status="OBSERVED_RUN_BOUND_CALLBACKS_ONLY" if accepted else "NO_ADMITTED_STABLE_CALLBACKS",
                package_pid_stable_across_snapshot=unique_pid, unity_process_log_observed=unity_lines > 0,
                target_ready_count=ready, target_submission_count=submitted, target_stable_count=stable,
                target_rejection_count=rejected, wrong_run_marker_count=wrong_run,
                malformed_or_out_of_order_count=malformed, process_fatal_log_count=fatal,
                target_stable_callbacks_admitted=accepted, actual_gpu_draw_verified=False,
                pixel_proof=False, white_mesh_repair_verified=False)


class Controls(unittest.TestCase):
    def setUp(self):
        self.run = "48126932976-1"
        self.ready = READY + " run=" + self.run
        self.sub = SUBMISSION + " run=" + self.run + " android=true vulkan=true exactBindings=true cameraGame=true"
        self.stable = STABLE + " run=" + self.run + " consecutiveFrames=30 exactBindings=true fullOriginalScene=true actualGameCamera=true gpuDrawVerified=false pixelProof=false"

    def line(self, msg, pid=321, tag="Unity"):
        return f"12-08 21:34:01.000 {pid} 322 I {tag} : {msg}"

    def result(self, *lines, before=321, after=321):
        return classify("\n".join(lines), self.run, before, after)

    def test_valid_callbacks_not_repair(self):
        q = self.result(self.line(self.ready), self.line(self.sub), self.line(self.stable))
        self.assertTrue(q["target_stable_callbacks_admitted"])
        self.assertFalse(q["actual_gpu_draw_verified"] or q["pixel_proof"] or q["white_mesh_repair_verified"])

    def test_launcher_only(self):
        self.assertFalse(self.result(self.line("Events injected: 1", tag="Monkey"))["unity_process_log_observed"])

    def test_wrong_pid(self):
        self.assertFalse(self.result(self.line(self.ready), self.line(self.sub), self.line(self.stable, pid=999))["target_stable_callbacks_admitted"])

    def test_pid_changed(self):
        self.assertFalse(self.result(self.line(self.ready), self.line(self.sub), self.line(self.stable), after=999)["target_stable_callbacks_admitted"])

    def test_pid_absent(self):
        self.assertFalse(self.result(self.line(self.ready), before=None, after=None)["package_pid_stable_across_snapshot"])

    def test_wrong_run(self):
        self.assertFalse(self.result(self.line(self.ready), self.line(self.sub), self.line(self.stable.replace(self.run, "1-1")))["target_stable_callbacks_admitted"])

    def test_wrong_tag(self):
        self.assertFalse(self.result(self.line(self.ready), self.line(self.sub), self.line(self.stable, tag="Other"))["target_stable_callbacks_admitted"])

    def test_out_of_order(self):
        self.assertFalse(self.result(self.line(self.ready), self.line(self.stable), self.line(self.sub))["target_stable_callbacks_admitted"])

    def test_short_streak(self):
        self.assertFalse(self.result(self.line(self.ready), self.line(self.sub), self.line(self.stable.replace("Frames=30", "Frames=29")))["target_stable_callbacks_admitted"])

    def test_duplicate_ready(self):
        self.assertFalse(self.result(self.line(self.ready), self.line(self.ready), self.line(self.sub), self.line(self.stable))["target_stable_callbacks_admitted"])

    def test_reject(self):
        self.assertFalse(self.result(self.line(self.ready), self.line(REJECT + " run=" + self.run), self.line(self.sub), self.line(self.stable))["target_stable_callbacks_admitted"])

    def test_fatal(self):
        self.assertFalse(self.result(self.line(self.ready), self.line(self.sub), self.line(self.stable), self.line("FATAL EXCEPTION: main", tag="AndroidRuntime"))["target_stable_callbacks_admitted"])

    def test_no_gpu_flag_promotion(self):
        self.assertFalse(self.result(self.line(self.ready), self.line(self.sub), self.line(self.stable.replace("gpuDrawVerified=false", "gpuDrawVerified=true")))["target_stable_callbacks_admitted"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--self-test", action="store_true")
    p.add_argument("--log", type=Path)
    p.add_argument("--run-id")
    p.add_argument("--pid-before", type=int)
    p.add_argument("--pid-after", type=int)
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    if a.self_test:
        unittest.main(argv=[__file__], verbosity=2)
    else:
        if not (a.log and a.run_id and a.out):
            p.error("--log, --run-id, --out are required")
        q = classify(a.log.read_text(errors="replace"), a.run_id, a.pid_before, a.pid_after)
        a.out.write_text(json.dumps(q, sort_keys=True) + "\n")
        print("RAFT_INDEPENDENT_GUEST_CALLBACK_AUDIT " + json.dumps(q, sort_keys=True))
