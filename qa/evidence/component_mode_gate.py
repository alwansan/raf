#!/usr/bin/env python3
"""Lab-only companion to existing menu_route_receipt.build_receipt.
No input, original scene, Android or runtime evidence is created here.
"""
import json
import re
import sys

RUN = re.compile(r"[0-9]+-[0-9]+")
MODE = re.compile(r"RAFT_PROOF_COMPONENT_ROUTE_ANNOTATED run=([0-9]+-[0-9]+) mode=(COMPONENT|LEGACY) input_injected=false")
BUILD = re.compile(r"RAFT_PROOF_MENU_ROUTE_BUILD run=([0-9]+-[0-9]+) matching_buttons=1 admitted_receivers=1 annotated=1")
PREFIXES = ("RAFT_PROOF_COMPONENT_ROUTE_ANNOTATED", "RAFT_PROOF_MENU_ROUTE_BUILD", "RAFT_PROOF_MENU_ROUTE_AUDIT_UNAVAILABLE")


def inspect(lines, run, expected, build):
    """Require an exact ordered marker pair plus existing strict build receipt.

    Pass the same bounded editor-log lines used by the existing build parser.
    This only identifies a build annotation mode, not live hit readiness.
    """
    if not isinstance(run, str) or not RUN.fullmatch(run) or expected not in ("COMPONENT", "LEGACY"):
        raise ValueError("mode_gate_arguments")
    keys1 = ("build_marker_count", "matching_buttons", "admitted_receivers", "annotations")
    keys0 = ("audit_unavailable_count", "wrong_run_count", "malformed_count")
    prior = isinstance(build, dict) and build.get("run_id") == run and build.get("unique_build_route_admitted") is True and build.get("status") == "UNIQUE_SERIALIZED_ROUTE_ANNOTATED" and all(type(build.get(k)) is int and build[k] == 1 for k in keys1) and all(type(build.get(k)) is int and build[k] == 0 for k in keys0)
    events = []
    count = bad = wrong = 0
    for line in lines:
        msg = line.strip()
        if not msg.startswith(PREFIXES):
            continue
        count += 1
        if count > 82:
            bad += 1
            break
        mode, row = MODE.fullmatch(msg), BUILD.fullmatch(msg)
        if not (mode or row):
            bad += 1
        elif (mode or row)[1] != run:
            wrong += 1
        else:
            events.append(("mode", mode[2]) if mode else ("build", "exact"))
    ok = bool(prior and not (bad or wrong) and events == [("mode", expected), ("build", "exact")])
    return dict(status="EXACT_BUILD_ANNOTATION_MODE" if ok else "ANNOTATION_MODE_NOT_ADMITTED", run_id=run, expected_mode=expected, admitted=ok, prior_build_admitted=bool(prior), relevant_marker_count=count, malformed_or_unavailable_count=bad, wrong_run_count=wrong, runtime_menu_ready_verified=False, original_menu_handler_executed=False, world_entry_verified=False, actual_gpu_draw_verified=False, white_mesh_repair_verified=False)


def self_test():
    run = "123-1"
    b = "RAFT_PROOF_MENU_ROUTE_BUILD run=123-1 matching_buttons=1 admitted_receivers=1 annotated=1"
    c = "RAFT_PROOF_COMPONENT_ROUTE_ANNOTATED run=123-1 mode=COMPONENT input_injected=false"
    l = c.replace("COMPONENT input", "LEGACY input")
    prior = dict(run_id=run, status="UNIQUE_SERIALIZED_ROUTE_ANNOTATED", unique_build_route_admitted=True, build_marker_count=1, matching_buttons=1, admitted_receivers=1, annotations=1, audit_unavailable_count=0, wrong_run_count=0, malformed_count=0)
    cases = [
        ("component", [c,b], "COMPONENT", prior, True),
        ("legacy", [l,b], "LEGACY", prior, True),
        ("legacy_not_component", [l,b], "COMPONENT", prior, False),
        ("component_not_legacy", [c,b], "LEGACY", prior, False),
        ("missing_mode", [b], "COMPONENT", prior, False),
        ("missing_build", [c], "COMPONENT", prior, False),
        ("reversed", [b,c], "COMPONENT", prior, False),
        ("duplicate_mode", [c,c,b], "COMPONENT", prior, False),
        ("conflicting_mode", [c,l,b], "COMPONENT", prior, False),
        ("duplicate_build", [c,b,b], "COMPONENT", prior, False),
        ("wrong_run_mode", [c.replace(run,"123-2"),b], "COMPONENT", prior, False),
        ("wrong_run_build", [c,b.replace(run,"123-2")], "COMPONENT", prior, False),
        ("malformed_mode", [c+" private_payload",b], "COMPONENT", prior, False),
        ("input_injected", [c.replace("false","true"),b], "COMPONENT", prior, False),
        ("annotation_missing", [c,b.replace("annotated=1","annotated=0")], "COMPONENT", prior, False),
        ("unavailable", [c,b,"RAFT_PROOF_MENU_ROUTE_AUDIT_UNAVAILABLE run=123-1"], "COMPONENT", prior, False),
        ("prior_rejected", [c,b], "COMPONENT", dict(prior,unique_build_route_admitted=False), False),
        ("prior_bool_count", [c,b], "COMPONENT", dict(prior,annotations=True), False),
        ("prior_wrong_run", [c,b], "COMPONENT", dict(prior,run_id="123-2"), False),
        ("unrelated_lines", ["unrelated",c,"ordinary editor log",b], "COMPONENT", prior, True),
        ("bounded_population", [c]*83+[b], "COMPONENT", prior, False),
    ]
    results = []
    for name,lines,expected,build,want in cases:
        q = inspect(lines,run,expected,build)
        assert q["admitted"] is want, name
        assert "private_payload" not in json.dumps(q), name
        assert not any(q[k] for k in ("runtime_menu_ready_verified", "original_menu_handler_executed", "world_entry_verified", "actual_gpu_draw_verified", "white_mesh_repair_verified")), name
        results.append(dict(case=name, admitted=want))
    print(json.dumps(dict(status="COMPONENT_MODE_GATE_LOCAL_PASS", controls=len(results), results=results, original_game=False, android=False, unity=False),sort_keys=True))


if __name__ == "__main__":
    if sys.argv[1:] != ["--self-test"]:
        raise SystemExit("Use --self-test; import inspect for integration")
    self_test()
