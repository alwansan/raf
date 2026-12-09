"""Capture exact classifier returns without replacing historical globals."""
import argparse
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from tools.gt_volumetric_unity.audit import read, need
from tools.gt_volumetric_unity.authored_direct_call_boundary import instructions
from tools.gt_volumetric_unity.authored_private_reaching_definition import HEADER
from tools.gt_volumetric_unity.authored_private_typed_distinct_store import validated_index
from tools.gt_volumetric_unity.authored_private_vector_boundary import classify_vector
from tools.gt_volumetric_unity.original_private_vector_boundary_census import observe as previous_observe
from tools.gt_volumetric_unity.original_private_typed_distinct_store_census import traced
from tools.gt_volumetric_unity.original_private_root_writer_census import scan
from tools.gt_volumetric_unity.original_private_root_writer_census_diagnostic import function, safe_failure

phase="setup"
CONTROL_EXPECTED=dict(status="AUTHORED_ROOT_WRITER_PROFILE_CONTROL_PASS",
    validated_vulkan11=1,distinct_loads=2,paired_views=2,classifier_returns=8,
    exact_replay_unchanged=True,trace_and_profile_restored=True,
    duplicate_return_rejected=True,missing_return_rejected=True,exception_cleanup_pass=True,
    historical_globals_unchanged=True,original_read=False,original_edges_admitted=False,
    production=False,device=False,XAPK=False)


def unchanged_globals():
    need(previous_observe.__globals__["traced"] is traced and
         previous_observe.__globals__["classify_vector"] is classify_vector and
         previous_observe.__globals__["previous_observe"].__globals__["traced"] is traced,"original_globals_unchanged")


def capture_frontier(rows,replay):
    """Observe only return identity/count; do not change calls or results."""
    need(sys.getprofile() is None and sys.gettrace() is None,"profile_available")
    returns=[]
    overflow=False
    code=classify_vector.__code__
    def observer(frame,event,arg):
        nonlocal overflow
        if event!="return" or frame.f_code is not code:return
        if len(returns)>=8:
            overflow=True
            return
        d=frame.f_locals
        kind="raw" if d.get("rows")==rows else "shadow"
        returns.append((kind,d.get("load_id"),arg))
    try:
        sys.setprofile(observer)
        historical=replay()
    finally:
        sys.setprofile(None)
    need(sys.getprofile() is None and sys.gettrace() is None,"profile_restored")
    need(not overflow and len(returns)==8,"profile_population")
    counts=Counter()
    for kind,lid,result in returns:
        expected=dict(decision="opaque_call" if kind=="raw" else "entry_without_store",hops=0,lanes=[])
        need(type(lid) is int and result==expected,"profile_frontier")
        counts[(kind,lid)]+=1
    raw={lid for kind,lid in counts if kind=="raw"}
    shadow={lid for kind,lid in counts if kind=="shadow"}
    need(len(raw)==2 and raw==shadow and len(counts)==4 and set(counts.values())=={2},"profile_pairing")
    return historical,raw


def calibrate(output):
    global phase
    phase="profile_control"
    source=HEADER+function(100,
        "%110 = OpFunctionCall %1 %200\n%300 = OpLoad %4 %22\n"
        "%111 = OpFunctionCall %1 %200\n%301 = OpLoad %4 %22")+function(200,"")
    with tempfile.TemporaryDirectory(prefix="gt-root-profile-authored-") as d:
        tmp=Path(d)
        asm=tmp/"control.spvasm";binary=tmp/"control.spv"
        asm.write_text(source,encoding="ascii")
        subprocess.run(["spirv-as","--target-env","vulkan1.1","--preserve-numeric-ids",str(asm),"-o",str(binary)],check=True)
        rows=instructions(binary.read_bytes())
        complete=validated_index(binary,rows)
        shadow=[row for row in rows if row[0]!=57]
        need(shadow!=rows and len(rows)-len(shadow)==2,"profile_control_view")
        def local(frame,event,arg):return local
        def run(omit=False,extra=False):
            result=[]
            for view in (rows,shadow):
                for lid in (300,301):
                    if omit and view is shadow and lid==301:continue
                    result.append(traced(classify_vector,(view,lid,complete),local))
            if extra:traced(classify_vector,(rows,300,complete),local)
            return result
        before=run()
        need(before==[dict(decision="opaque_call",hops=0,lanes=[])]*2+
             [dict(decision="entry_without_store",hops=0,lanes=[])]*2,"profile_control_results")
        captured,ids=capture_frontier(rows,run)
        need(captured==before==run() and ids=={300,301},"profile_control_identity")
        for kwargs in (dict(omit=True),dict(extra=True)):
            try:capture_frontier(rows,lambda:run(**kwargs))
            except ValueError as exc:need(str(exc)=="profile_population","profile_negative_reason")
            else:raise ValueError("profile_negative_accepted")
            need(sys.getprofile() is None and sys.gettrace() is None,"profile_restored")
        def fail():raise RuntimeError("authored_failure")
        try:capture_frontier(rows,fail)
        except RuntimeError as exc:need(str(exc)=="authored_failure","profile_exception")
        else:raise ValueError("profile_exception")
        need(sys.getprofile() is None and sys.gettrace() is None,"profile_restored")
        unchanged_globals()
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(CONTROL_EXPECTED,sort_keys=True,indent=2)+"\n")
    print("GT_AUTHORED_ROOT_WRITER_PROFILE_CONTROL "+json.dumps(CONTROL_EXPECTED,sort_keys=True),flush=True)


def observe(a):
    global phase
    phase="receipt_authentication"
    receipt=json.loads(read(a.vector_actual,256*1024))
    need(receipt["run"]==48412026489 and receipt["conclusion"]=="success" and
         receipt["independent_aggregate_pass"] and receipt["authored_calibration_independent_pass"] and receipt["private_cleanup_pass"],"receipt")
    expected=receipt["observed"]
    need(expected["distinct_loads"]==2 and expected["terminal_lanes"]==8 and
         expected["first_shuffle_certified_lanes"]==8 and all(g["decision"]=="entry_without_store" and g["hops"]==0 for g in expected["groups"]),"frontier_exact")
    failure=json.loads(read(a.diagnostic_failure,256*1024))
    control=json.loads(read(a.profile_control,256*1024))
    need(failure["run"]==48415656622 and failure["conclusion"]=="failure" and
         failure["failed_phase"]=="exact_prior_replay" and failure["failed_gate"]=="historical_globals" and
         failure["authored_calibration_independent_pass"] and failure["private_cleanup_pass"] and
         not failure["original_scan_reached"] and not failure["artifact_published"],"failure_receipt")
    need(failure["calibration"]["validated_vulkan11"]==8 and
         failure["calibration"]["unchanged_scanner"] and
         failure["calibration"]["status"]=="AUTHORED_PRIVATE_ROOT_WRITER_CENSUS_PASS","scanner_calibration")
    need(control==CONTROL_EXPECTED,"profile_control")
    phase="exact_prior_replay"
    p=a.private/"1/named.spv"
    raw=read(p,1024*1024);rows=instructions(raw)
    historical,captured=capture_frontier(rows,lambda:previous_observe(a))
    need(historical==expected,"exact_prior_replay")
    print("GT_ROOT_WRITER_EXACT_FRONTIER_REPLAY_PASS",flush=True)
    unchanged_globals()
    phase="original_scan"
    census=scan(p,rows,captured)
    print("GT_ROOT_WRITER_EXPLICIT_SCAN_PASS",flush=True)
    phase="final_aggregate"
    need(read(p,1024*1024)==raw,"original_bytes")
    return dict(status="OBSERVED_ORIGINAL_PRIVATE_ROOT_WRITER_CENSUS",
        prior_run=48412026489,prior_exact=True,validated_original_replayed=True,
        classifier_globals_unchanged=True,distinct_loads=2,terminal_lanes=8,
        **census,previous_shadow_edges=40,opaque_wrapper_lanes=6,additional_edges_applied=0,
        static_census_only=True,complete_alias_analysis=False,call_order_or_reaching_definition_proven=False,
        original_edges_admitted=False,original_tracer_changed=False,executable_binary_changed=False,
        original_production_gate_changed=False,private_names_or_payload_exported=False,
        negative_nonuse_proven=False,numeric_equivalence_verified=False,final_output_verified=False,
        production=False,device=False,XAPK=False)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--calibrate",action="store_true")
    for k in ("prior","calibration","private","integration","integration-prior",
              "census-prior","whole-prior","branch-prior","structure-prior","switch-prior",
              "original-switch-prior","shadow-prior","reference-shadow-prior","frontier-prior",
              "terminal-actual","authored-actual","census-actual","predicate-actual","typed-actual",
              "typed-census-actual","arithmetic-calibration","arithmetic-actual","vector-calibration",
              "vector-actual","diagnostic-failure","profile-control","output"):
        p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    allowed=set("profile_available profile_restored profile_population profile_frontier profile_pairing profile_control_view profile_control_results profile_control_identity profile_negative_reason profile_negative_accepted profile_exception original_globals_unchanged failure_receipt scanner_calibration profile_control".split())
    try:
        if a.calibrate:
            calibrate(a.output)
            return
        need(all(v is not None for k,v in vars(a).items() if k!="calibrate"),"profile_control")
        o=observe(a)
    except Exception as exc:
        label="gate="+str(exc) if isinstance(exc,ValueError) and str(exc) in allowed else safe_failure(exc)
        print("GT_ORIGINAL_PRIVATE_ROOT_WRITER_PROFILE_CENSUS_FAILED phase="+phase+" "+label,file=sys.stderr,flush=True)
        raise SystemExit(1) from None
    a.output.write_text(json.dumps(o,sort_keys=True,indent=2)+"\n")
    print("GT_ORIGINAL_PRIVATE_ROOT_WRITER_CENSUS "+json.dumps(o,sort_keys=True),flush=True)


if __name__=="__main__":
    main()
