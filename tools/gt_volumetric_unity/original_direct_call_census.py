"""Private reference-only call census; original memory gate is unchanged."""
import argparse
import inspect
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

from tools.gt_volumetric_unity.authored_direct_call_boundary import Module, instructions
from tools.gt_volumetric_unity.authored_matrix_vertex_private import same_block_memory_edges
from tools.gt_volumetric_unity.compiled_matrix_output_dependency import trace_side
from tools.gt_volumetric_unity.compiled_reflection import reflect, members, paired
from tools.gt_volumetric_unity.audit import need, read


def typed_disassembly(path, rows):
    # spirv-val was already called by reflect. Use disassembly solely as an
    # independent complete result-type index; never publish it.
    p = subprocess.run(["spirv-dis", "--raw-id", str(path)], capture_output=True, timeout=30)
    need(p.returncode == 0 and 0 < len(p.stdout) <= 8*1024*1024, "disassembly")
    defs = []
    for line in p.stdout.decode("utf-8").splitlines():
        m = re.match(r"^\s*%(\d+)\s*=\s*(Op\w+)(?:\s+%(\d+))?(?:\s|$)", line)
        if m:
            defs.append((int(m[1]), m[2], int(m[3]) if m[3] else None))
    need(len(defs) == len({i for i,_,_ in defs}), "disassembly_duplicate")
    types = {i for i,op,_ in defs if op.startswith("OpType")}
    values = {i:t for i,op,t in defs if t in types and not op.startswith("OpType") and op != "OpFunction"}
    binary_calls = {a[1]:a[0] for op,a in rows if op == 57}
    need(binary_calls == {i:t for i,op,t in defs if op == "OpFunctionCall"}, "call_disassembly_identity")
    return values


def capture_unchanged_trace(raw, ref, targets):
    # Trace the exact historical helper at its opaque barrier line. No edit,
    # monkeypatch, changed safe set or change to the returned edges.
    code = same_block_memory_edges.__code__
    lines, start = inspect.getsourcelines(same_block_memory_edges)
    matches = [start+i for i,s in enumerate(lines) if 'reason="opaque_barrier_"+str(op2);break' in s]
    need(len(matches)==1, "opaque_barrier_line")
    events = []
    def local(frame, event, arg):
        if event == "line" and frame.f_lineno == matches[0]:
            d = frame.f_locals
            if d["op2"] == 57:
                need(len(d["a2"]) >= 3, "barrier_call")
                events.append((d["a2"][1], d["sc"], d["id_"], d["lane"]))
        return local
    def global_trace(frame, event, arg):
        return local if event == "call" and frame.f_code is code else None
    old = sys.gettrace()
    need(old is None, "existing_trace_hook")
    try:
        sys.settrace(global_trace)
        traced = trace_side(raw, ref, targets)
    finally:
        sys.settrace(old)
    baseline = trace_side(raw, ref, targets)
    need(traced == baseline, "instrumentation_changed_result")
    need(len(events) == len(set(events)), "duplicate_barrier_event")
    return baseline, events


def census(path, raw, model):
    rows = instructions(raw)
    m = Module(rows)
    indexed = typed_disassembly(path, rows)
    need(all(indexed.get(i) == t for i,t in m.values.items()), "known_type_index_drift")
    m.values.update(indexed)
    calls = {a[1]:a for op,a in rows if op == 57}
    need(len(calls) == sum(op==57 for op,_ in rows), "duplicate_calls")
    need(len(calls) <= 4096 and len(m.functions)<=4096, "call_population_bound")
    classes = {}; storage = Counter(); features = Counter(); read_storage = Counter(); write_storage = Counter()
    for i,a in calls.items():
        reason, lanes = m.call(a)
        classes[i] = reason
        sig = m.signature(a[2])
        if sig is None:
            features["signature_unresolved"] += 1
            continue
        ret, params, body = sig
        if ret != a[0] or len(params)!=len(a[3:]) or any(m.values.get(x)!=t for x,(t,_) in zip(a[3:],params,strict=True)):
            features["call_type_unresolved_or_mismatch"] += 1
            continue
        features["signature_exact"] += 1
        ptrs = [m.types[t][1][0] for t,_ in params if m.types.get(t,(0,()))[0]==32]
        if ptrs:
            features["pointer_parameter_calls"] += 1
            storage.update(str(x) for x in ptrs)
        if any(op==57 for op,_ in body): features["callee_nested_call"] += 1
        if sum(op==248 for op,_ in body)!=1: features["callee_non_single_block"] += 1
        if any(op==61 for op,_ in body): features["callee_direct_load"] += 1
        if any(op==62 for op,_ in body): features["callee_direct_store"] += 1
        for op,b in body:
            if op not in (61,62): continue
            ptr = b[2] if op==61 else b[0]
            kind,t = m.types.get(m.values.get(ptr),(0,()))
            key = str(t[0]) if kind==32 and t else "unknown"
            (read_storage if op==61 else write_storage)[key] += 1
        if reason == "pure_single_block":
            need(lanes is not None and len(lanes)==m.width(ret), "pure_shape")
    counts = Counter(classes.values())
    need(sum(counts.values())==len(calls), "classification_total")
    return dict(model=model, functions=len(m.functions), call_sites=len(calls),
                distinct_callees=len({a[2] for a in calls.values()}),
                classification=dict(sorted(counts.items())),
                signature_and_body_features=dict(sorted(features.items())),
                pointer_parameter_storage_occurrences=dict(sorted(storage.items())),
                direct_load_pointer_storage_occurrences_per_call=dict(sorted(read_storage.items())),
                direct_store_pointer_storage_occurrences_per_call=dict(sorted(write_storage.items())),
                pure_call_admission_is_structural_only=True), classes


def observe(a):
    prior = json.loads(read(a.prior,256*1024))
    cal = json.loads(read(a.calibration,256*1024))
    need(prior["run"]==48358857319 and prior["conclusion"]=="success" and prior["private_cleanup_pass"],"prior")
    need(cal["run"]==48366769788 and cal["conclusion"]=="success" and cal["independent_aggregate_pass"],"calibration")
    o=cal["observed"]
    need((o["valid_binary_controls"],o["malformed_call_controls"],o["admitted_pure_calls"],o["rejected_valid_calls"])==(13,6,7,6),"calibration_population")
    integ = json.loads(read(a.integration,256*1024))
    prior_integ=json.loads(read(a.integration_prior,256*1024))
    need(prior_integ["run"]==48289326016 and prior_integ["conclusion"]=="success" and prior_integ["private_cleanup_pass"],"integration_prior")
    need(integ==prior_integ["observed"] and integ["integration"]["outside_ordinal12_unchanged"],"integration_replay")
    results=[]; refs=[]
    for stage,model in ((1,0),(0,4)):
        p=a.private/str(stage)/"named.spv"
        raw=read(p,1024*1024)
        ref=reflect(p,model);refs.append(ref)
        q, classes=census(p,raw,model)
        if model==0:
            expected,_=members(ref,True)
            need(len(expected)==2 and all(len(x)==1 for x in expected.values()),"reference_named_population")
            targets=[]
            for _,(r,) in sorted(expected.items()):
                need(r["type"]=="mat4" and r["matrix_stride"]==16 and not r["array"],"reference_matrix_layout")
                targets.append((tuple(r["descriptor"]),r["offset"],"square_mat4"))
            baseline,events=capture_unchanged_trace(raw,ref,targets)
            previous=prior["observed"]["stage_rows"][0]["matrix_output_dependency"]
            need(baseline["rows"]==[x["reference"] for x in previous["pairs"]],"prior_rows")
            need({k:v for k,v in baseline.items() if k!="rows"}==previous["reference_trace"],"prior_trace")
            md=baseline["memory_diagnostics"]
            need(len(events)==md["opaque_barrier_57"]==50,"barrier_total")
            by_storage=Counter(str(sc) for _,sc,_,_ in events)
            need(by_storage=={"6":14,"7":36},"barrier_storage")
            need(all(i in classes for i,_,_,_ in events),"barrier_call_resolution")
            by_class=Counter(classes[i] for i,_,_,_ in events)
            storage_class=Counter(str(sc)+":"+classes[i] for i,sc,_,_ in events)
            q.update(prior_reference_trace_exact=True,opaque_call_barrier_events=len(events),
                     distinct_barrier_call_sites=len({i for i,_,_,_ in events}),
                     barrier_events_by_storage=dict(sorted(by_storage.items())),
                     barrier_events_by_class=dict(sorted(by_class.items())),
                     barrier_events_by_storage_and_class=dict(sorted(storage_class.items())),
                     barrier_events_mapped=len(events),barrier_relaxation_applied=False)
        results.append(q)
    need(paired(*refs)==prior["observed"]["reference_pair"],"reference_interface")
    return dict(status="OBSERVED_REFERENCE_DIRECT_CALL_CENSUS",selected_ordinal=12,
                prior_run=48358857319,calibration_run=48366769788,
                integration_replay_exact=True,reference_pair_exact=True,
                validated_reference_modules=2,stage_rows=results,original_tracer_changed=False,
                barrier_relaxation_applied=False,negative_nonuse_proven=False,
                runtime_parameter_semantics_verified=False,original_numeric_visual_verified=False,
                private_names_or_payload_exported=False,production=False,device=False,XAPK=False)


def main():
    p=argparse.ArgumentParser()
    for k in ("prior","calibration","private","integration","integration-prior","output"):
        p.add_argument("--"+k,required=True,type=Path)
    a=p.parse_args()
    # Keep original reference operands and exceptions out of the public log.
    try:
        o=observe(a)
    except Exception as exc:
        print("GT_REFERENCE_DIRECT_CALL_CENSUS_FAILED "+type(exc).__name__,file=sys.stderr)
        raise SystemExit(1) from None
    a.output.write_text(json.dumps(o,indent=2,sort_keys=True)+"\n")
    print("GT_REFERENCE_DIRECT_CALL_CENSUS "+json.dumps(o,sort_keys=True))

if __name__=="__main__":
    main()
