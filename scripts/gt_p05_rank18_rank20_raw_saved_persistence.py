#!/usr/bin/env python3
"""Reproduce exact failed rank18/20 source stage with bounded editor diagnostics.
No relaxation of numerical, texture, keyword or independent YAML predicates.
"""
import argparse,contextlib,json
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_rank18_rank20_complete_saved_material as old
BASE,need,dump=old.BASE,old.need,old.dump
EDITOR=Path("android-port/Experiments/GT/Editor/P05Rank18Rank20RawSavedPersistence.cs")
BLOCKED=BASE/"p05-rank18-rank20-complete-saved-material-blocked-49312388078.json"

DIAGNOSTIC=BASE/"p05-rank18-rank20-complete-saved-material-diagnostic-blocked-49314599539.json"

FIXTURE="Shader \"Hidden/GTColorRepresentationFixture\"\n{\n Properties {\n  _Plain (\"Plain\", Color) = (0,0,0,1)\n  [HDR] _Hdr (\"HDR\", Color) = (0,0,0,1)\n  [Gamma] _Gamma (\"Gamma\", Color) = (0,0,0,1)\n }\n SubShader { Pass {\n  CGPROGRAM\n  #pragma vertex vert\n  #pragma fragment frag\n  #include \"UnityCG.cginc\"\n  float4 vert(float4 v:POSITION):SV_POSITION { return UnityObjectToClipPos(v); }\n  float4 frag():SV_Target { return float4(1,1,1,1); }\n  ENDCG\n } }\n}\n"
WRITE_ORDER=BASE/"p05-rank18-rank20-saved-material-write-order-blocked-49319260295.json"

REPRESENTATION=BASE/"p05-rank18-rank20-color-representation-blocked-49323159492.json"

def previous():
    old.previous()
    c=json.loads(REPRESENTATION.read_text());v=c["editor_phase"];m=v["materials"]
    need(c["run"]==49323159492 and c["head"]=="9ed749263ff31c85511c532e0b86388eb5971b58"
         and c["job"]==151771722144 and c["conclusion"]=="failure" and c["cleanup_pass"]
         and c["source_stage_pass"] and c["artifact_api_and_upload_log_digest_agree"]
         and c["editor_evidence_step_pass"] and not c["strict_material_gate_pass"]
         and v["run_identity_verified"] and v["phase"]==6228 and v["colorControls"]
         and v["projectColorSpace"]==v["activeColorSpace"]=="Linear" and len(m)==1 and m[0]["rank"]==18
         and all(m[0][k]["serialized"]==[6,2] and m[0][k]["colorVector"]==[6,2] and m[0][k]["colorUlp"]==[0,0,2,0,0] and m[0][k]["colorTransforms"]==[2,0,0,0] for k in ("setterColor","rewriteColor","reapplyColor"))
         and not v["complete"],"representation_receipt")
    w=json.loads(WRITE_ORDER.read_text());v=w["editor_phase"];m=v["materials"]
    need(w["run"]==49319260295 and w["head"]=="225dfb62cbd04846c4bb97c2539a3daf6b644c4a"
         and w["job"]==151757640514 and w["conclusion"]=="failure" and w["cleanup_pass"]
         and w["source_stage_pass"] and w["artifact_api_and_upload_log_digest_agree"]
         and v["run_identity_verified"] and v["phase"]==6228 and len(m)==1
         and m[0]["rank"]==18 and m[0]["allSavedBefore"] and m[0]["allSavedAfterRewrite"]
         and m[0]["reapplyAttempted"] and all(m[0][k]==[0,2,0] for k in ("setterMismatch","rewriteMismatch","reapplyMismatch"))
         and not v["complete"] and not w["strict_material_gate_pass"],"write_order_receipt")
    d=json.loads(DIAGNOSTIC.read_text());v=d["editor_phase"];m=v["materials"]
    need(d["run"]==49314599539 and d["head"]=="f2ee9908da7593753ba39727fb439d93187dd92f" and d["job"]==151741045090
         and d["conclusion"]=="failure" and d["source_stage_pass"] and d["editor_evidence_step_pass"]
         and d["cleanup_pass"] and not d["independent_aggregate_pass"] and not d["strict_material_gate_pass"]
         and d["artifact_api_and_upload_log_digest_agree"] and v["run_identity_verified"]
         and v["phase"]==6228 and len(m)==1 and m[0]["rank"]==18
         and m[0]["allSavedBefore"] and not m[0]["numericBeforeSave"]
         and m[0]["numericMismatchBefore"]==2 and m[0]["emptyKeywordApiBefore"]
         and not v["complete"],"diagnostic_receipt")
    r=json.loads(BLOCKED.read_text())
    need(r["run"]==49312388078 and r["job"]==151733149775
         and r["head"]=="49d9504789d102dd5a3bad19e81c6872c5419dd5"
         and r["conclusion"]=="failure" and r["source_stage_pass"] and r["authored_controls_pass"]
         and r["unity_step_failed"] and r["unity_exit_code"]==2 and r["cleanup_pass"]
         and r["artifact_count"]==0 and not r["editor_phase_receipt_retained"]
         and not r["independent_aggregate_pass"] and not r["strict_material_gate_pass"],"blocked_receipt")
    need(r["source_stage"]["saved_numeric_binary32_lanes"]==65 and
         r["source_stage"]["same_source_material_numeric_texenv_join"] and d["source_stage"]==r["source_stage"]==w["source_stage"]==c["source_stage"],"blocked_scope")
    return r

def stage(a):
    r=previous()
    with patch.object(old,"EDITOR",EDITOR):q=old.stage(a)
    need(q==r["source_stage"],"exact_failed_stage_replay")
    with (a.project/"Assets/GTColorRepresentationFixture.shader").open("x") as f:f.write(FIXTURE)
    return q

def witness(w,n):
    """Reconcile actual private getter words against source and independent reference."""
    need(type(w) is dict and set(w)=={"floatBits","colors"},"witness_schema")
    need(w["floatBits"]==[s["bits"][0] for s in n["floats"]],"float_api")
    need(len(w["colors"])==len(n["colors"]),"color_population")
    flags=[0,0,0]; exact=0; rgb_mismatch=0
    for x,s in zip(w["colors"],n["colors"],strict=True):
        fields=("candidateColor","candidateVector","candidateStored","referenceColor","referenceVector","referenceStored")
        need(set(x)=={"flag",*fields} and type(x["flag"]) is int and 0<=x["flag"]<3,"witness_fields")
        flags[x["flag"]]+=1
        for k in fields:
            need(type(x[k]) is list and len(x[k])==4 and all(type(b) is int and -2**31<=b<2**31 for b in x[k]),"witness_words")
        b=s["bits"];g=x["candidateColor"]
        need(x["candidateStored"]==x["referenceStored"]==b,"witness_stored")
        need(g==x["candidateVector"]==x["referenceColor"]==x["referenceVector"],"witness_reference")
        need(g[3]==b[3],"witness_alpha")
        exact+=sum(a==v for a,v in zip(g,b,strict=True))
        rgb_mismatch+=sum(g[j]!=b[j] for j in range(3))
    need(exact+rgb_mismatch==4*len(n["colors"]),"witness_partition")
    return dict(color_properties_by_flag=flags,source_exact_color_lanes=exact,
                source_api_rgb_mismatch_lanes=rgb_mismatch,reference_exact_color_lanes=4*len(n["colors"]),
                stored_exact_color_lanes=4*len(n["colors"]),source_exact_float_lanes=len(n["floats"]))

def verify(a):
    previous()
    r,_=old.previous()
    with patch.object(old.tx,"EDITOR",EDITOR):q=old.tx.verify(a)
    need(q==r["observed"],"texenv_result_replay")
    p=a.project/"GTPrivate";state=json.loads((p/"numeric-input-state.json").read_text())
    need(set(state)=={"numeric-input.json","all-numeric-input.json"} and all(old.sha((p/n).read_bytes())==h for n,h in state.items()),"numeric_input_drift")
    cfg,full=(json.loads((p/n).read_text()) for n in ("numeric-input.json","all-numeric-input.json"))
    v=json.loads((p/"result.json").read_text())
    need(cfg["runId"]==full["runId"]==v["runId"]==a.run_id and v["rawPersistenceComplete"] and v["allSavedComplete"] and v["colorControls"]
         and v["activeColorSpace"]==v["projectColorSpace"]=="Linear","raw_receipt")
    need((a.project/"Assets/GTColorRepresentationFixture.shader").read_bytes()==FIXTURE.encode(),"fixture_drift")
    for n,m,o,row in zip(cfg["materials"],full["materials"],v["materials"],q["rows"],strict=True):
        i=row["ordinal"];rank=row["rank"];f,c,df,dc,u=old.COUNTS[rank]
        need(n["ordinal"]==m["ordinal"]==i and n["rank"]==m["rank"]==rank and
             (len(m["floats"]),len(m["colors"]),len(n["floats"]),len(n["colors"]))==(f,c,df,dc),"numeric_order")
        need(all(o[k] is True for k in ("emptyKeywordApiBefore","emptyKeywordApiAfter","allSavedBefore","allSavedAfter","referenceBefore","referenceAfter"))
             and (o["allSavedFloatCount"],o["allSavedColorCount"],o["numericFloatCount"],o["numericColorCount"])==(f,c,df,dc),"raw_editor")
        before=witness(o["rawBefore"],n);after=witness(o["rawAfter"],n)
        need(o["rawBefore"]==o["rawAfter"] and before==after,"reload_getter_drift")
        need(o["numericMismatchBefore"]==o["numericMismatchAfter"]==before["source_api_rgb_mismatch_lanes"]
             and o["numericBeforeSave"] is o["numericAfterReload"] is (before["source_api_rgb_mismatch_lanes"]==0),"strict_api_observation")
        if rank==18:need(before["source_api_rgb_mismatch_lanes"]==2 and before["color_properties_by_flag"]==[2,0,0],"rank18_reproduction")
        _,d=old.tx.yaml_material((a.project/"Assets/GTNative"/("m%d.mat"%i)).read_bytes())
        old.verify_numeric(d,m)
        saved=d["m_SavedProperties"];fs=old.tx.entries(saved["m_Floats"]);cs=old.tx.entries(saved["m_Colors"])
        old.verify_numeric(dict(d,m_SavedProperties=dict(saved,m_Floats={x["name"]:fs[x["name"]] for x in n["floats"]},
                         m_Colors={x["name"]:cs[x["name"]] for x in n["colors"]})),n)
        row.update(saved_float_entries=f,saved_color_entries=c,saved_numeric_binary32_lanes=f+4*c,
                   declared_float_entries=df,declared_color_entries=dc,declared_numeric_binary32_lanes=df+4*dc,
                   undeclared_saved_numeric_entries=u,undeclared_saved_binary32_lanes=f+4*c-df-4*dc,
                   declared_numeric_api_exact=o["numericBeforeSave"] and o["numericAfterReload"],
                   all_saved_numeric_serialized_exact=True,all_saved_numeric_yaml_exact=True,
                   source_empty_serialized_keyword_lanes_exact=True,authored_reference_getters_exact=True,
                   getter_readback_stable=True,private_witness_counts=before)
    old.augment(q,True)
    strict=all(r["declared_numeric_api_exact"] for r in q["rows"])
    need(v["numericComplete"] is strict and not strict,"strict_gate_separation")
    q.update(status="OBSERVED_P05_RANK18_RANK20_RAW_SAVED_PERSISTENCE",
             prior_color_representation_run=49323159492,source_raw_persistence_verified=True,
             authored_reference_getters_verified=True,strict_source_numeric_api_exact=strict,
             source_serialized_keywords_restored=True,source_saved_numeric_serialization_verified=True,
             source_saved_numeric_properties_restored=False,source_declared_numeric_properties_restored=False,
             all_source_saved_property_families_restored=False,undeclared_properties_runtime_effect_verified=False,
             source_variant_execution_verified=False,original_material_binding_verified=False,
             source_shader_uniform_execution_verified=False,game=False,device=False,production=False,XAPK=False)
    return q

def selftest():
    previous();old.selftest();need(EDITOR.is_file(),"editor")
    import copy
    n=dict(floats=[dict(bits=[1])],colors=[dict(bits=[2,3,4,5])])
    fields=("candidateColor","candidateVector","referenceColor","referenceVector")
    x=dict(flag=0,candidateStored=[2,3,4,5],referenceStored=[2,3,4,5],**{k:[2,7,4,5] for k in fields})
    w=dict(floatBits=[1],colors=[x])
    need(witness(w,n)["source_api_rgb_mismatch_lanes"]==1,"witness_fixture")
    for key in ("candidateColor","candidateStored","referenceColor","referenceStored","candidateVector","referenceVector"):
        bad=copy.deepcopy(w);bad["colors"][0][key][0]+=1
        try:witness(bad,n)
        except ValueError:pass
        else:raise AssertionError("mutated witness accepted")
    print("GT_P05_RANK18_RANK20_RAW_SAVED_PERSISTENCE_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","guard"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run-id");a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.run_id and a.project.is_absolute() and a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-native-mip-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q=stage(a) if a.mode=="stage" else verify(a)
        dump(a.out,q);print("GT_P05_RANK18_RANK20_RAW_SAVED_PERSISTENCE_SAFE "+json.dumps(q,sort_keys=True))
    except Exception as e:
        known={"blocked_receipt","blocked_scope","exact_failed_stage_replay","paths","numeric_yaml_population","numeric_yaml_float","numeric_yaml_color","numeric_yaml_keywords","numeric_editor","numeric_receipt","texenv_result_replay"}
        print("GT_P05_RANK18_RANK20_RAW_SAVED_PERSISTENCE_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
