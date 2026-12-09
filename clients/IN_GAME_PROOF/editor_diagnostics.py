#!/usr/bin/env python3
"""Bounded, privacy-preserving diagnostics for the private Unity editor.

Only fixed categories, compiler codes, known gate names and counts leave the
runner. A signal is not a root-cause finding. No raw lines/paths, assets,
exception messages, stack frames, credentials or project data are emitted.
"""
import argparse
import collections
import json
import re
import unittest
from pathlib import Path

GATES = frozenset("""
missing_private_plan environment not_reentrant private_inputs candidate_packet
require_vulkan_configuration original_build_scene_order private_file_preimage
candidate_import saved_texture_slots unique_texture_slots imported_texture_edges
imported_keywords no_unsaved_scenes original_scene_anchors
original_scene_unique_binding full_scene_context import_no_disk_drift
full_scene_context_manifest full_scene_renderer_census full_scene_hierarchy_depth
prepared_build_entry prepared_build_state prepared_build_platform prepared_build_scene_drift
prepared_build_clone_drift prepared_build_shader_drift prepared_build_graphics_api
sdk_transition_plan sdk_transition_clone_drift sdk_transition_shader_drift sdk_transition_original_drift
sdk_transition_reentrant sdk_transition_unresolved_script sdk_transition_non_owner_edit
sdk_transition_duplicate_edit sdk_transition_change_count sdk_transition_missing_receipt
sdk_transition_receipt sdk_transition_output_drift
clone_outside_target_scene build_copy_target
no_prior_observer postbuild_gate
inspection_prior_setup inspection_existing_target inspection_new_scene inspection_active_target
inspection_target_dirty inspection_restore_active inspection_close_target inspection_restore_exact
""".split())
CHECKPOINTS = (
    "ENTRY", "VULKAN_SET", "OWNER_INPUT_VALIDATED", "BUILDER_CALL", "SDK_REWRITE_PLANNED",
    "PREPARE_BEGIN", "OWNER_OUTPUT_VALIDATED", "PLAN_VALIDATED",
    "ASSETS_VALIDATED", "SCENE_OPEN", "RENDERERS_ENUMERATED", "ANCHORS_VALIDATED",
    "BINDING_VALIDATED", "SCENE_VALIDATED", "SCENE_RESTORED", "PREBUILD",
    "PREPROCESS_VALIDATED", "BUILD_COPY_TARGET", "POSTBUILD",
)
# These patterns indicate observations only, never independently a root cause.
SIGNALS = {
    "license_failure_signal": r"(?i)no valid unity license|no valid license|failed to activate|license activation failed|licensing error|no license found|not entitled to use",
    "package_resolution_failure": r"(?i)failed to resolve packages|error resolving packages|an error occurred while resolving packages|package resolution failed|unable to resolve package",
    "script_compilation_failure": r"(?i)scripts have compiler errors|compilation failed|script compilation failed|error\s+CS\d{4}\b",
    "execute_method_failure": r"(?i)execute method .* (?:could not be found|not found)|executeMethod.*(?:threw|not found)|execute method .*exception|aborting batchmode due to failure",
    "shader_error": r"(?i)\bshader error\b|failed to compile shader|shader compilation failed",
    "disk_space_failure": r"(?i)no space left on device|disk full|not enough disk space",
    "memory_failure_signal": r"(?i)out of memory|outofmemoryexception|could not allocate memory|cannot allocate memory|oom-kill",
    "import_worker_failure": r"(?i)asset import worker.*(?:crash|failed|exit code)|import worker.*(?:crash|unexpectedly exited)",
    "crash_signal": r"(?i)segmentation fault|fatal signal|received signal SIG(?:SEGV|ABRT|BUS)|native crash reporting",
    "asset_import_signal": r"(?i)start importing|importing asset|asset pipeline refresh|assetimportworker",
    "script_compile_signal": r"(?i)compiling scripts|script compilation|assembly compilation|compilation started",
    "domain_reload_signal": r"(?i)reloadassemblies|domain reload|reloading assemblies",
    "batch_abort_signal": r"(?i)aborting batchmode|batchmode quit.*failure|batchmode quit.*error",
}
EXCEPTION_TYPES = frozenset("""
BuildFailedException InvalidOperationException ArgumentException
ArgumentNullException ArgumentOutOfRangeException NullReferenceException
FileNotFoundException DirectoryNotFoundException IOException
UnauthorizedAccessException TypeLoadException ReflectionTypeLoadException
MissingMethodException DllNotFoundException TypeInitializationException
OutOfMemoryException InvalidDataException UnityException
""".split())
SCENE_PHASES = frozenset('SCENE_OPEN SCENE_INSPECT RENDERER_ENUM SCENE_ANCHORS MESH_BINDING SCENE_CONTEXT SCENE_HIERARCHY SCENE_RESTORE'.split())
SCENE_KINDS = frozenset('BuildFailedException NullReferenceException ArgumentException InvalidOperationException IOException OtherException'.split())
COMPILED = {k: re.compile(v) for k,v in SIGNALS.items()}
MAX_LINE = 1024 * 1024
MAX_CODES = 64
RUN = re.compile(r"\d+-\d+")


def classify(lines, *, run_id, exit_code, editor_entered, log_present):
    if not RUN.fullmatch(run_id):
        raise ValueError("invalid run ID")
    codes, exceptions, gates, signals, checkpoints = (collections.Counter() for _ in range(5))
    scene_failures = collections.Counter()
    scene_census = []
    sdk_transitions = []
    oversized = wrong_run = unknown_gate = 0
    for raw in lines:
        if len(raw) > MAX_LINE:
            oversized += 1
            continue
        for key, pattern in COMPILED.items():
            if pattern.search(raw):
                signals[key] += 1
        for code in re.findall(r"\berror\s+(CS[0-9]{4})\b", raw, re.I):
            code = code.upper()
            if code in codes or len(codes) < MAX_CODES:
                codes[code] += 1
        for name in re.findall(r"\b([A-Za-z][A-Za-z0-9]+Exception)\b", raw):
            if name in EXCEPTION_TYPES:
                exceptions[name] += 1
        for gate in re.findall(r"\bRAFT_PROOF_GATE ([a-z_]+)\b", raw):
            if gate in GATES:
                gates[gate] += 1
            else:
                unknown_gate += 1
        for phase, observed_run in re.findall(r"\bRAFT_PROOF_(?:CHECKPOINT_|GATE_)([A-Z_]+) run=(\d+-\d+)\b",raw):
            if phase not in CHECKPOINTS:
                continue
            if observed_run != run_id:
                wrong_run += 1
            else:
                checkpoints[phase] += 1
        for observed_run, phase, kind in re.findall(r"\bRAFT_PROOF_SCENE_FAILURE run=(\d+-\d+) phase=([A-Z_]+) kind=([A-Za-z]+)\b",raw):
            if observed_run != run_id:
                wrong_run += 1
            elif phase in SCENE_PHASES and kind in SCENE_KINDS:
                scene_failures[phase+":"+kind] += 1
        for observed_run,*values in re.findall(r"\bRAFT_PROOF_SCENE_CENSUS run=(\d+-\d+) expected=(\d{1,7}) actual=(\d{1,7}) matched=(\d{1,7}) duplicates=(\d{1,7}) roots=(\d{1,7}) depth=(\d{1,7}) expected_depth=(\d{1,7})\b",raw):
            if observed_run != run_id:
                wrong_run += 1
            elif len(scene_census)<32:
                scene_census.append(dict(zip(("expected","actual","matched","duplicates","roots","depth","expected_depth"),map(int,values))))
        for observed_run, changes, changed in re.findall(r"\bRAFT_PROOF_SDK_TRANSITION run=(\d+-\d+) changed_script_pointers=(\d{1,7}) scene_changed=(true|false)\b",raw):
            if observed_run != run_id:
                wrong_run += 1
            elif len(sdk_transitions)<16:
                sdk_transitions.append(dict(changed_script_pointers=int(changes),scene_changed=changed=="true"))
    reached = [x for x in CHECKPOINTS if checkpoints[x]]
    return dict(run_id=run_id, exit_code=exit_code, editor_entered=editor_entered,
                editor_log_present=log_present, compiler_error_codes=dict(codes),
                exception_type_counts=dict(exceptions), known_gate_failure_counts=dict(gates),
                unknown_gate_count=unknown_gate, observed_signal_counts=dict(signals),
                scene_failure_counts=dict(scene_failures), scene_census=scene_census,
                sdk_transitions=sdk_transitions,
                run_bound_checkpoint_counts=dict(checkpoints), last_expected_checkpoint=reached[-1] if reached else None,
                wrong_run_marker_count=wrong_run, oversized_line_count=oversized,
                cause_confirmed=False, game_runtime=False, white_mesh_repair_verified=False)


def bounded_lines(path):
    with path.open("r",encoding="utf-8",errors="replace") as f:
        while True:
            line=f.readline(MAX_LINE+1)
            if not line:
                break
            if len(line)>MAX_LINE and not line.endswith("\n"):
                yield line
                while True:
                    tail=f.readline(MAX_LINE+1)
                    if not tail or tail.endswith("\n"):
                        break
                continue
            yield line


class Controls(unittest.TestCase):
    def result(self, *lines):
        return classify(lines, run_id="123-1", exit_code=1, editor_entered=True, log_present=True)
    def test_compiler(self):
        q=self.result("private/path.cs(10,1): error CS0246: private type")
        self.assertEqual(q["compiler_error_codes"],{"CS0246":1})
        self.assertFalse(q["cause_confirmed"])
    def test_import_and_packages(self):
        q=self.result("Start importing secret", "Failed to resolve packages: secret")
        self.assertEqual(q["observed_signal_counts"]["asset_import_signal"],1)
        self.assertEqual(q["observed_signal_counts"]["package_resolution_failure"],1)
    def test_gate_allowlist(self):
        q=self.result("BuildFailedException: RAFT_PROOF_GATE candidate_import","RAFT_PROOF_GATE private_path_secret")
        self.assertEqual(q["known_gate_failure_counts"],{"candidate_import":1})
        self.assertEqual(q["unknown_gate_count"],1)
        self.assertNotIn("private_path_secret",json.dumps(q))
    def test_wrong_run(self):
        q=self.result("RAFT_PROOF_CHECKPOINT_ENTRY run=123-2","RAFT_PROOF_CHECKPOINT_ENTRY run=123-1","RAFT_PROOF_GATE_PREBUILD run=123-1")
        self.assertEqual(q["wrong_run_marker_count"],1)
        self.assertEqual(q["last_expected_checkpoint"],"PREBUILD")
    def test_no_raw_leak(self):
        q=self.result("NullReferenceException: supersecret /private/file","No space left on device /secret")
        self.assertNotIn("supersecret",json.dumps(q))
        self.assertNotIn("/secret",json.dumps(q))
        self.assertEqual(q["exception_type_counts"],{"NullReferenceException":1})
        self.assertEqual(q["observed_signal_counts"]["disk_space_failure"],1)
    def test_scene_failure_allowlist(self):
        q=self.result("RAFT_PROOF_SCENE_FAILURE run=123-1 phase=SCENE_ANCHORS kind=NullReferenceException",
                      "RAFT_PROOF_SCENE_FAILURE run=123-1 phase=SCENE_RESTORE kind=ArgumentException",
                      "RAFT_PROOF_SCENE_FAILURE run=123-2 phase=SCENE_CONTEXT kind=ArgumentException",
                      "RAFT_PROOF_SCENE_FAILURE run=123-1 phase=PRIVATE_IDENTIFIER kind=OtherException")
        self.assertEqual(q["scene_failure_counts"],{"SCENE_ANCHORS:NullReferenceException":1,"SCENE_RESTORE:ArgumentException":1})
        self.assertEqual(q["wrong_run_marker_count"],1)
        self.assertNotIn("PRIVATE_IDENTIFIER",json.dumps(q))
        self.assertFalse(q["cause_confirmed"])
    def test_scene_census_allowlist(self):
        q=self.result("RAFT_PROOF_SCENE_CENSUS run=123-1 expected=44439 actual=44439 matched=44439 duplicates=0 roots=1 depth=8 expected_depth=8 private/path",
                      "RAFT_PROOF_SCENE_CENSUS run=123-2 expected=2 actual=1 matched=1 duplicates=0 roots=1 depth=2 expected_depth=2")
        self.assertEqual(q["scene_census"],[dict(expected=44439,actual=44439,matched=44439,duplicates=0,roots=1,depth=8,expected_depth=8)])
        self.assertEqual(q["wrong_run_marker_count"],1)
        self.assertNotIn("private/path",json.dumps(q))
    def test_sdk_transition_allowlist(self):
        q=self.result("RAFT_PROOF_SDK_TRANSITION run=123-1 changed_script_pointers=42 scene_changed=true private/path",
                      "RAFT_PROOF_SDK_TRANSITION run=123-2 changed_script_pointers=0 scene_changed=false",
                      "RAFT_PROOF_CHECKPOINT_OWNER_OUTPUT_VALIDATED run=123-1")
        self.assertEqual(q["sdk_transitions"],[dict(changed_script_pointers=42,scene_changed=True)])
        self.assertEqual(q["wrong_run_marker_count"],1)
        self.assertEqual(q["last_expected_checkpoint"],"OWNER_OUTPUT_VALIDATED")
        self.assertNotIn("private/path",json.dumps(q))
    def test_unknown_failure(self):
        q=self.result("arbitrary unknown private cause")
        self.assertFalse(q["cause_confirmed"] or q["game_runtime"] or q["white_mesh_repair_verified"])
        self.assertEqual(q["observed_signal_counts"],{})
    def test_oversize(self):
        self.assertEqual(self.result("x"*(MAX_LINE+1))["oversized_line_count"],1)
    def test_transient_license_ipc_not_failure(self):
        q=self.result("Connection attempt to License Client failed because channel doesn't exist")
        self.assertNotIn("license_failure_signal",q["observed_signal_counts"])


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--private-dir",type=Path)
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    if a.self_test:
        unittest.main(argv=[__file__],verbosity=2)
        return
    if not (a.private_dir and a.out):
        p.error("private dir and output required")
    d=a.private_dir
    run=(d/"run-id").read_text().strip()
    entered=(d/"editor-entered").is_file() and (d/"editor-entered").read_text().strip()==run
    ep=d/"editor-exit-code"
    rc=int(ep.read_text().strip()) if ep.is_file() else None
    logs=[d/"editor.log",d/"editor-stdout.log"]
    q=classify((line for path in logs if path.is_file() for line in bounded_lines(path)),
               run_id=run,exit_code=rc,editor_entered=entered,log_present=logs[0].is_file())
    a.out.write_text(json.dumps(q,sort_keys=True)+"\n")
    print("RAFT_INDEPENDENT_EDITOR_DIAGNOSTICS "+json.dumps(q,sort_keys=True))

if __name__=="__main__":
    main()
