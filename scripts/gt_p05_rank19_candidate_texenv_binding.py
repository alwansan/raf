#!/usr/bin/env python3
"""Bind exact source TexEnv slots to the previously verified source-derived ShaderLab.
The private shader is byte-identical to the prior original-name candidate.
No original exported GUID, numeric saved properties, variant execution or game proof.
"""
import argparse,contextlib,json
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_rank19_native_texenv_binding as shell

BASE=shell.BASE
EDITOR=Path("android-port/Experiments/GT/Editor/P05Rank19CandidateTexEnvBinding.cs")
PROOF=BASE/"p05-rank19-native-texenv-binding-actual-49286133829.json"
CANDIDATE=BASE/"p05-nineteenth-weighted-residual-native-original-name-actual-49213980223.json"
need=shell.need
sha=shell.sha
dump=shell.dump

def previous():
    shell.previous()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49286133829 and r["head"]=="d58cf57a6d5991657b9430504ffb85b796fc266f" and r["conclusion"]=="success" and r["actual_observed"] and r["independent_aggregate_pass"] and r["strict_texenv_gate_pass"] and r["cleanup_pass"] and r["artifact_api_and_upload_log_digest_agree"] and q["all_source_texenv_shell_bindings_exact"] and q["authored_shell_only"] and q["materials"]==2 and q["texture_slots"]==18 and q["bound_slots"]==16 and q["null_slots"]==2 and q["distinct_targets"]==11 and q["source_uv_components"]==72,"shell_receipt")
    c=json.loads(CANDIDATE.read_text());v=c["observed"];s=v["source_stage"]
    need(c["run"]==49213980223 and c["head"]=="6a36fbacf5a17e42a5a7a7e270b9da928c5d817b" and c["conclusion"]=="success" and c["independent_aggregate_pass"] and c["cleanup_pass"] and v["both_full_exact"] and v["all_four_native_passes_module_parity"] and v["original_name_compile_verified"] and v["equal_debug_stripped_module_sets"]==82 and v["different_debug_stripped_module_sets"]==0 and s["source_properties"]==21 and s["native_pass_count"]==4 and s["expected_routes"]==[16,13,8,4] and s["source_stage_slots"]==74 and s["source_unique_programs"]==58 and s["shader_sha256"][0]=="f57615238681275d802c78a243ebbe26ba24796e39a11142d801081322ce0ccd","candidate_receipt")
    return r,s

def candidate_bytes(data,expected):
    need(type(data) is bytes and 0<len(data)<=64*1024*1024 and sha(data)==expected["shader_sha256"][0],"candidate_bytes")
    return data.decode("utf-8")

def stage(a):
    r,expected=previous()
    prop=shell.rank.prop;prior_stage=prop.native.stage
    captured=[]
    def capture(args):
        q=prior_stage(args)
        need(q==expected and not captured,"candidate_stage_replay")
        data=(args.project/"Assets/GTNative0.shader").read_bytes()
        control=(args.project/"Assets/GTNative1.shader").read_bytes()
        need(sha(control)==expected["shader_sha256"][1],"control_hash")
        captured.append(candidate_bytes(data,expected))
        return q
    def material_shader(names):
        need(len(captured)==1 and len(names)==9,"candidate_capture")
        return captured[0]
    with patch.object(prop.native,"stage",side_effect=capture),patch.object(shell,"EDITOR",EDITOR),patch.object(shell,"shader_text",side_effect=material_shader):
        q=shell.stage(a)
    need(q==r["source_stage"] and len(captured)==1,"shell_source_replay")
    candidate_bytes((a.project/shell.SHADER).read_bytes(),expected)
    q.pop("authored_shell_only")
    q.update(status="STAGED_P05_RANK19_CANDIDATE_TEXENV_BINDING",prior_texenv_run=49286133829,prior_candidate_run=49213980223,exact_source_derived_candidate_bytes=True,authored_shell_only=False,source_properties=21,source_passes=4,previously_compiled_routes=41,previously_compared_module_sets=82)
    return q

def verify(a):
    r,expected=previous()
    candidate=candidate_bytes((a.project/shell.SHADER).read_bytes(),expected)
    with patch.object(shell,"EDITOR",EDITOR),patch.object(shell,"shader_text",side_effect=lambda names:candidate):
        q=shell.verify(a)
    need(q==r["observed"],"prior_structural_binding_replay")
    v=json.loads((a.project/"GTPrivate/result.json").read_text())
    need(v["candidatePropertyCount"]==21 and v["candidateTextureCount"]==9 and v["candidateColorCount"]==3 and v["candidateFloatRangeCount"]==9 and v["candidatePassCount"]==4 and v["candidateSupported"] is True,"candidate_editor_shape")
    q.pop("all_source_texenv_shell_bindings_exact")
    for row in q["rows"]:
        row["source_candidate_identity_exact"]=row.pop("shader_shell_identity_exact")
    q.update(status="OBSERVED_P05_RANK19_CANDIDATE_TEXENV_BINDING",prior_texenv_run=49286133829,prior_candidate_run=49213980223,exact_source_derived_candidate_bytes=True,authored_shell_only=False,source_properties=21,source_passes=4,source_color_properties=3,source_float_range_properties=9,previously_compiled_routes=41,previously_compared_module_sets=82,source_candidate_supported_in_editor=True,all_source_texenv_candidate_bindings_exact=True,source_saved_numeric_properties_restored=False,source_serialized_keywords_restored=False,source_variant_execution_verified=False)
    return q

def selftest():
    r,s=previous();shell.selftest()
    # The candidate comparison is independent of the editor, including byte mutation.
    fixture=b"authored hash test"
    need(candidate_bytes(fixture,{"shader_sha256":[sha(fixture)]})==fixture.decode(),"candidate_positive")
    try:candidate_bytes(fixture+b"x",{"shader_sha256":[sha(fixture)]})
    except ValueError:pass
    else:raise AssertionError("candidate mutation accepted")
    print("GT_P05_RANK19_CANDIDATE_TEXENV_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","guard"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.run_id and a.project.is_absolute() and a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-native-mip-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        dump(a.out,q);print("GT_P05_RANK19_CANDIDATE_TEXENV_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as ex:
        known={"shell_receipt","candidate_receipt","candidate_bytes","candidate_stage_replay","control_hash","candidate_capture","shell_source_replay","prior_structural_binding_replay","candidate_editor_shape","paths"}
        print("GT_P05_RANK19_CANDIDATE_TEXENV_BLOCKED type="+type(ex).__name__+" code="+(str(ex) if str(ex) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
