#!/usr/bin/env python3
"""Measure actually emitted Android Vulkan masks, not forced compiler requests.
Authored witnesses only; never original runtime or production admission.
"""
import argparse,contextlib,json,shutil
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_weighted_residual_engine_pragma as prior
from scripts import gt_p05_top_weighted_residual_named_routes as named
from scripts import gt_verify_921_shader_bundle as bundle
from scripts.w1_recover_depth_passes import stage_variants
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from scripts.gt_keyword_candidate_plan import mode_of
need=prior.need
RECEIPT=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-top-weighted-residual-engine-pragma-actual-49086648355.json")
EDITOR=Path("android-port/Experiments/GT/Editor/P05EngineBundleProbe.cs")
def previous():
    r=json.loads(RECEIPT.read_text());q=r["observed"]
    need(r["run"]==49086648355 and r["head"]=="4a2dedc017e8240359821e8914c6eef5903a0ef2" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"],"prior_receipt")
    need(q["compiler_rows"]==144 and q["all_source_passes_public"] and q["authored_marker_shader_only"] and all(a["exact"]==a["requested"] and a["paired_missing"]==a["projected_missing"]==0 for p in q["pass_results"] for a in p["arms"]) and sum(p["arms"][1]["outside_source_exact"] for p in q["pass_results"])==43,"prior_scope")
    return q
def stage(a):
    q=previous()
    with patch.object(prior,"EDITOR",EDITOR):
        st=prior.stage(a)
    # Reuse exact previously compiled authored control and native pragma inputs.
    need(st==q["source_stage"],"exact_source_stage_replay")
    return dict(status="STAGED_P05_ACTUAL_ENGINE_BUNDLE_WITNESS",source_stage=st,source_replay_exact=True,authored_shader_count=6,forced_variant_collection=False,requested_api_recompile=False,original_materials_staged=False,production=False,game=False,device=False,XAPK=False)
def classify(sets,req):
    names=req["names"];u=set(names);paired=set(req["paired"]);projected=set(req["projected"])
    masks={sum(1<<i for i,n in enumerate(names) if n in key) for key in sets}
    exact={sum(1<<i for i,n in enumerate(names) if n in key) for key in sets if key<=u}
    return dict(full_keyword_sets=len(sets),projected_masks=len(masks),exact_source_universe_masks=len(exact),sets_with_extra_keywords=sum(not key<=u for key in sets),
        paired_present=len(masks&paired),projected_present=len(masks&projected),paired_exact=len(exact&paired),projected_exact=len(exact&projected),
        paired_missing=len(paired-masks),projected_missing=len(projected-masks),outside_source_projected=len(masks-paired-projected),outside_source_exact=len(exact-paired-projected))
def selftest():
    previous()
    r=classify({frozenset({"A"}),frozenset({"A","B","EXTRA"}),frozenset(),frozenset({"B"})},{"names":["A","B"],"paired":[1],"projected":[3]})
    need(r["paired_present"]==r["paired_exact"]==1 and r["projected_present"]==1 and r["projected_exact"]==0 and r["outside_source_exact"]==2 and r["sets_with_extra_keywords"]==1,"classification_control")
    print("GT_P05_ENGINE_BUNDLE_CONTROLS_PASS")
def verify(a):
    import UnityPy
    stage=json.loads(a.staged.read_text());old=previous()
    need(stage["status"]=="STAGED_P05_ACTUAL_ENGINE_BUNDLE_WITNESS" and stage["source_stage"]==old["source_stage"] and stage["source_replay_exact"] and not stage["forced_variant_collection"],"stage_receipt")
    raw=(a.project/"GTKeywordRequests.json").read_bytes();need(prior.sha(raw)==old["source_stage"]["request_sha256"],"request_sha")
    req=json.loads(raw)["passes"];need(len(req)==3,"request_population")
    u=json.loads((a.project/"ProbeResults/gt-engine-bundle-editor.json").read_text())
    p=a.project/"ProbeResults/Private/gt-engine-pragmas"
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=256*1024*1024 and a.decoder.is_file(),"bundle_path")
    blob=p.read_bytes()
    need(u["unityVersion"]=="2021.3.45f2" and u["androidVulkanOnly"] and u["complete"] and u["shaderCount"]==6 and u["errors"]==0 and u["defaultMaterials"]==6 and u["instancedMaterials"]==4 and u["bundleSha256"]==prior.sha(blob) and u["requestSha256"]==prior.sha(raw) and not u["variantCollectionCreated"],"editor_receipt")
    env=UnityPy.load(blob)
    trees={}
    for obj in env.objects:
        if obj.type.name!="Shader":continue
        t=obj.read_typetree();n=t["m_ParsedForm"]["m_Name"]
        if n.startswith("Hidden/GT/P05Pragma"):
            need(n not in trees,"duplicate_shader")
            trees[n]=t
    need(len(trees)==6,"shader_population")
    results=[]
    for r in req:
        for arm in (0,1):
            n="Hidden/GT/P05Pragma%d_%d"%(r["index"],arm)
            t=trees[n];parsed=t["m_ParsedForm"];names=parsed["m_KeywordNames"]
            need(len(names)==len(set(names)) and len(names)<=256 and list(t["platforms"])==[18],"bundle_shader_table")
            subs=parsed["m_SubShaders"];need(len(subs)==1 and len(subs[0]["m_Passes"])==1,"pass_topology")
            item=subs[0]["m_Passes"][0];need(item["m_Type"]==0 and mode_of(item["m_State"])==(prior.MODES[r["index"]] if arm else "Untagged"),"pass_mode")
            [(platform,segments)]=list(decoded_platforms(t));need(platform==18,"vulkan_platform")
            entries=records(segments);cache={};sets={};counts={};unknown={}
            vs=stage_variants(item["progVertex"]);fs=stage_variants(item["progFragment"])
            need(bool(vs),"missing_vertex_rows")
            combined=not fs
            for label,rows,model in (("vs",vs,0),("fs",fs or vs,4)):
                keys=set();missing=0;need(len(rows)<=8192,"row_budget")
                for _,_,row in rows:
                    idx=row["m_KeywordIndices"];need(type(idx) is list and len(idx)==len(set(idx)) and all(type(i) is int and 0<=i<len(names) for i in idx) and not row.get("m_GlobalKeywordIndices") and not row.get("m_LocalKeywordIndices"),"keyword_indices")
                    key=frozenset(names[i] for i in idx);ix=row["m_BlobIndex"]
                    need(type(ix) is int and 0<=ix<len(entries),"blob_index")
                    if ix not in cache:cache[ix]=bundle.vulkan_execution_models(entries[ix][1],str(a.decoder))
                    if model not in cache[ix]:missing+=1;continue
                    keys.add(key)
                sets[label]=keys;counts[label]=len(rows);unknown[label]=missing
            both=sets["vs"]&sets["fs"]
            results.append(dict(pass_index=r["index"],arm="engine_tagged" if arm else "explicit_untagged",combined_fragment_table=combined,
                serialized_rows=counts,rows_without_required_execution_model=unknown,decoded_blob_count=len(cache),
                vertex=classify(sets["vs"],r),fragment=classify(sets["fs"],r),both_stages=classify(both,r)))
    return dict(status="OBSERVED_P05_ACTUAL_ENGINE_BUNDLE_MASKS",prior_compiler_run=49086648355,source_stage_exact=True,unity_version=u["unityVersion"],android_vulkan_only=True,authored_shader_count=6,default_material_count=6,instanced_material_count=4,bundle_sha256=prior.sha(blob),observations=results,forced_variant_collection=False,original_shader_binary_compiled_here=False,original_stage_sharing_verified=False,original_runtime_keyword_mapping_verified=False,original_keyword_scope_verified=False,production=False,game=False,device=False,XAPK=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.project.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-engine-bundle-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        named.write_json(a.out,q)
        print("GT_P05_ENGINE_BUNDLE_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"prior_receipt","prior_scope","exact_source_stage_replay","stage_receipt","request_sha","request_population","bundle_path","editor_receipt","duplicate_shader","shader_population","bundle_shader_table","pass_topology","pass_mode","vulkan_platform","missing_vertex_rows","row_budget","keyword_indices","blob_index","paths"}
        print("GT_P05_ENGINE_BUNDLE_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
