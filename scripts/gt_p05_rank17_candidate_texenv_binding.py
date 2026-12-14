#!/usr/bin/env python3
"""Bind exact source TexEnv slots to the previously verified source-derived ShaderLab.
The private shader is byte-identical to the prior original-name candidate.
No original exported GUID, numeric saved properties, variant execution or game proof.
"""
import argparse,contextlib,json
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_rank17_native_texenv_binding as shell

BASE=shell.BASE
EDITOR=Path("android-port/Experiments/GT/Editor/P05Rank17CandidateTexEnvBinding.cs")
PROOF=BASE/"p05-rank17-native-texenv-binding-actual-49365332886.json"
CANDIDATE=BASE/"p05-seventeenth-weighted-residual-native-original-name-actual-49202455065.json"
need=shell.need
sha=shell.sha
dump=shell.dump

def previous():
    shell.previous()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49365332886 and r["head"]=="89f9efb2df7e2d0fed1a828ae1ce511d18631045" and r["conclusion"]=="success" and r["actual_observed"] and r["independent_aggregate_pass"] and r["strict_gate_pass"] and r["cleanup_pass"] and r["artifact_api_and_upload_log_digest_agree"] and q["all_source_texenv_shell_bindings_exact"] and q["authored_shell_only"] and q["materials"]==2 and q["texture_slots"]==12 and q["bound_slots"]==7 and q["null_slots"]==5 and q["distinct_targets"]==5 and q["source_uv_components"]==48,"shell_receipt")
    c=json.loads(CANDIDATE.read_text());v=c["observed"];s=v["source_stage"]
    need(c["run"]==49202455065 and c["head"]=="d14305d8aa8a5fae6e3ee276d6df2a52a733e888" and c["conclusion"]=="success" and c["actual_observed"] and c["independent_aggregate_pass"] and c["cleanup_pass"] and c["artifact_api_and_upload_log_digest_agree"] and v["both_full_exact"] and v["all_four_native_passes_module_parity"] and v["original_name_compile_verified"] and v["equal_debug_stripped_module_sets"]==82 and v["different_debug_stripped_module_sets"]==0 and s["source_properties"]==11 and s["native_pass_count"]==4 and s["expected_routes"]==[16,13,8,4] and s["source_stage_slots"]==74 and s["source_unique_programs"]==58 and s["shader_sha256"][0]=="345adc76dfe05e0d07881802bb16b341e75794d9c09dd98a6e174ad1557428a8","candidate_receipt")
    return r,s

def prior_stage():
    # Exact aggregate from the successful shell job's stage marker; the
    # historical receipt retained the final aggregate only.
    return dict(status="STAGED_P05_RANK17_NATIVE_TEXENV_BINDING",prior_readability_run=49361183187,prior_gpu_run=49363252922,exact_source_readability_replay=True,materials=2,texture_names=6,texture_slots=12,bound_slots=7,null_slots=5,distinct_targets=5,local_slots=7,external_slots=0,source_uv_components=48,slot_weighted_bytes=33598296,distinct_bytes=22413432,authored_shell_only=True,source_identifiers_published=False,source_payloads_published=False,production=False,game=False,device=False,XAPK=False)

def reconcile_shell(q,r):
    old=r["observed"]
    # Original receipt is a bounded subset of the logged final result.
    for k,v in old.items():
        if k=="rows":
            need(len(q[k])==len(v)==2 and all(all(x[n]==z for n,z in y.items()) for x,y in zip(q[k],v,strict=True)),"prior_structural_binding_replay")
        else:need(q[k]==v,"prior_structural_binding_replay")
    need(q["status"]=="OBSERVED_P05_RANK17_NATIVE_TEXENV_BINDING" and q["texture_names"]==6 and q["local_source_slots"]==7 and q["external_source_slots"]==0 and q["shared_slot_references"]==2 and q["prior_readability_run"]==49361183187 and q["prior_gpu_run"]==49363252922 and all(x["shader_shell_identity_exact"] and x["texture_slots"]==6 for x in q["rows"]),"prior_structural_binding_replay")

def candidate_bytes(data,expected):
    need(type(data) is bytes and 0<len(data)<=64*1024*1024 and sha(data)==expected["shader_sha256"][0],"candidate_bytes")
    return data.decode("utf-8")

def stage(a):
    r,expected=previous()
    prop=shell.rank.prop;source_stage=prop.native.stage
    captured=[]
    def capture(args):
        q=source_stage(args)
        need(q==expected and not captured,"candidate_stage_replay")
        data=(args.project/"Assets/GTNative0.shader").read_bytes()
        control=(args.project/"Assets/GTNative1.shader").read_bytes()
        need(sha(control)==expected["shader_sha256"][1],"control_hash")
        captured.append(candidate_bytes(data,expected))
        return q
    def material_shader(names):
        need(len(captured)==1 and len(names)==6,"candidate_capture")
        return captured[0]
    with patch.object(prop.native,"stage",side_effect=capture),patch.object(shell,"EDITOR",EDITOR),patch.object(shell,"shader_text",side_effect=material_shader):
        q=shell.stage(a)
    need(q==prior_stage() and len(captured)==1,"shell_source_replay")
    candidate_bytes((a.project/shell.SHADER).read_bytes(),expected)
    q.pop("authored_shell_only")
    q.update(status="STAGED_P05_RANK17_CANDIDATE_TEXENV_BINDING",prior_texenv_run=49365332886,prior_candidate_run=49202455065,exact_source_derived_candidate_bytes=True,authored_shell_only=False,source_properties=11,source_passes=4,previously_compiled_routes=41,previously_compared_module_sets=82)
    return q

def verify(a):
    r,expected=previous()
    candidate=candidate_bytes((a.project/shell.SHADER).read_bytes(),expected)
    with patch.object(shell,"EDITOR",EDITOR),patch.object(shell,"shader_text",side_effect=lambda names:candidate):
        q=shell.verify(a)
    reconcile_shell(q,r)
    v=json.loads((a.project/"GTPrivate/result.json").read_text())
    need(v["candidatePropertyCount"]==11 and v["candidateTextureCount"]==6 and v["candidateFloatRangeCount"]==5 and v["candidatePassCount"]==4 and v["candidateSupported"] is True,"candidate_editor_shape")
    q.pop("all_source_texenv_shell_bindings_exact")
    for row in q["rows"]:
        row["source_candidate_identity_exact"]=row.pop("shader_shell_identity_exact")
    q.update(status="OBSERVED_P05_RANK17_CANDIDATE_TEXENV_BINDING",prior_texenv_run=49365332886,prior_candidate_run=49202455065,exact_source_derived_candidate_bytes=True,authored_shell_only=False,source_properties=11,source_passes=4,source_color_properties=0,source_float_range_properties=5,previously_compiled_routes=41,previously_compared_module_sets=82,source_candidate_supported_in_editor=True,all_source_texenv_candidate_bindings_exact=True,source_saved_numeric_properties_restored=False,source_serialized_keywords_restored=False,source_variant_execution_verified=False)
    return q

def selftest():
    r,s=previous();shell.selftest()
    # The candidate comparison is independent of the editor, including byte mutation.
    fixture=b"authored hash test"
    need(candidate_bytes(fixture,{"shader_sha256":[sha(fixture)]})==fixture.decode(),"candidate_positive")
    try:candidate_bytes(fixture+b"x",{"shader_sha256":[sha(fixture)]})
    except ValueError:pass
    else:raise AssertionError("candidate mutation accepted")
    print("GT_P05_RANK17_CANDIDATE_TEXENV_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","guard"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.run_id and a.project.is_absolute() and a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-native-mip-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        dump(a.out,q);print("GT_P05_RANK17_CANDIDATE_TEXENV_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as ex:
        known={"shell_receipt","candidate_receipt","candidate_bytes","candidate_stage_replay","control_hash","candidate_capture","shell_source_replay","prior_structural_binding_replay","candidate_editor_shape","paths"}
        print("GT_P05_RANK17_CANDIDATE_TEXENV_BLOCKED type="+type(ex).__name__+" code="+(str(ex) if str(ex) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
