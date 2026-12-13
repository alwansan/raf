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
from scripts import gt_p05_second_weighted_residual_translation as second
from scripts import gt_p05_second_weighted_residual_named_pairs as pair
from scripts import gt_p05_second_weighted_residual_route_audit as audit
from scripts import gt_original_921_all_variants as av
from scripts import gt_original_921_keyword_routes as kr
from scripts.w1_recover_depth_passes import variant_key
need=second.need
MAT=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-second-weighted-residual-same-export-material-actual-49100478626.json")
UNITY=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-second-weighted-residual-unity-pairs-actual-49101397850.json")
EDITOR=Path("android-port/Experiments/GT/Editor/P05SecondEngineBundleProbe.cs")
COUNTS=[8,13,8,4]
ORPHANS=[8,0,0,0]
SIZES=[5,9,3,4]
MODES=["ForwardBase","ForwardAdd","Deferred","ShadowCaster"]
PRAGMAS=["multi_compile_fwdbase","multi_compile_fwdadd_fullshadows","multi_compile_prepassfinal","multi_compile_shadowcaster"]

def previous():
    m=json.loads(MAT.read_text());u=json.loads(UNITY.read_text())
    need(m["run"]==49100478626 and u["run"]==49101397850 and all(x["conclusion"]=="success" and x["independent_aggregate_pass"] and x["cleanup_pass"] for x in (m,u)),"prior_receipts")
    p,q=m["observed"],u["observed"]
    need(p["exact_same_raw_export_shader48_guid_verified"] and p["exact_selected_material_trace_yaml_joins"]==p["selected_serialized_keyword_pass_parity"]==5 and p["material_keyword_lane_totals"]=={"valid_keyword":0,"invalid_keyword":0,"disabled_pass":0} and p["shader_keyword_flag_population"]=={"0":27} and q["both_full_exact"] and q["common_route_stage_entries"]==q["equal_debug_stripped_module_sets"]==66 and not q["original_runtime_keyword_mapping_verified"],"prior_scope")

def request(row):
    p=row["pass"];names=[x["name"] for x in row["keyword_universe"]]
    need(len(names)==SIZES[p] and len(set(names))==len(names),"keyword_population")
    universe=set(names)
    def mask(keys):
        need(set(keys)<=universe and len(keys)==len(set(keys)),"route_set")
        return sum(1<<i for i,n in enumerate(names) if n in keys)
    exact=sorted(mask(x["enabled"]) for x in row["routes"])
    projected=sorted(mask(x) for x in row["unmatched_vertex_keywords"])
    need(len(exact)==COUNTS[p] and len(projected)==ORPHANS[p] and len(set(exact+projected))==len(exact)+len(projected),"route_partition")
    eligible=universe<=prior.PUBLIC
    out=dict(index=p,eligible=eligible,keyword_count=len(names),public_keyword_count=len(universe&prior.PUBLIC),paired_count=len(exact),projected_count=len(projected),instancing_bit_present="INSTANCING_ON" in universe)
    if eligible:out.update(names=names,paired=exact,projected=projected,arms=[0,1,2] if p==1 else [0,1])
    return out

def shader(req,arm):
    p=req["index"];names=req["names"]
    need(req["eligible"] and set(names)<=prior.PUBLIC and arm in req["arms"] and len(names)<=9,"public_only")
    label="P05Pragma%d_%d"%(p,arm)
    lines=['Shader "Hidden/GT/'+label+'" {','SubShader { Pass {']
    if arm:lines.append('Tags { "LightMode"="'+MODES[p]+'" }')
    lines+=["HLSLPROGRAM","#pragma target 3.5","#pragma vertex vert_img","#pragma fragment frag"]
    if arm:
        lines+=["#pragma "+("multi_compile_fwdadd" if arm==2 else PRAGMAS[p])]
        if req["instancing_bit_present"]:lines.append("#pragma multi_compile_instancing")
    else:lines+=["#pragma multi_compile __ "+n for n in names]
    lines+=['#include "UnityCG.cginc"']
    for i,n in enumerate(names):
        lines+=["#if defined("+n+")","#define GT_KW_%d 1.0"%i,"#else","#define GT_KW_%d 0.0"%i,"#endif"]
    lines+=["float4 frag(v2f_img i):SV_Target {return float4(("+ "+".join("GT_KW_%d*%.1f"%(i,1<<i) for i in range(len(names)))+")/512.0,0,0,1);}", "ENDHLSL","} } Fallback Off","}"]
    return "\n".join(lines)+"\n"

def stage(a):
    previous();captured=[]
    def source(tree,private):
        p=pair.prior();q=audit.audit_tree(tree,private)
        need(all(p[k]==v for k,v in q.items()),"route_replay")
        pc=second.pc;parsed=tree["m_ParsedForm"];tables=[pc.records(s) for platform,s in pc.decoded_platforms(tree) if platform==4]
        need(len(tables)==1,"table")
        exact,orphans,passes,distinct=av.enumerate_all(parsed,tables[0],variants=pc.stage_variants,permutation=variant_key,linker=pc.linked_program,topology=(4,33,8,58))
        need([mode_of(x["original_state"]) for x in passes]==MODES and parsed["m_KeywordFlags"]==[0]*27,"source_topology")
        packet,stats=kr.keyword_routes(parsed,exact,orphans,passes)
        need(stats["source_exact_keyword_routes_by_pass"]==COUNTS and stats["source_unmatched_vertex_keyword_sets_by_pass"]==ORPHANS and stats["source_keyword_universe_size_by_pass"]==SIZES,"source_routes")
        removed=[pair.choose(o,exact,parsed["m_KeywordNames"],distinct)[1] for o in orphans]
        need(len(removed)==8 and len(set(removed))==1,"projected_bit")
        bit=next(iter(removed[0]))
        captured.append(([request(r) for r in packet],bit=="INSTANCING_ON",bit in prior.PUBLIC))
        return dict(source_stage_slots=74,source_unique_programs=58)
    with patch.object(second,"translate_tree",side_effect=source):q=second.actual(a)
    need(q["exact_priority_replay"] and q["original_source_unchanged"] and q["source_candidate"]["scene_slots"]==1772 and len(captured)==1,"source_replay")
    requests,is_instancing,is_public=captured[0];eligible=[r for r in requests if r["eligible"]]
    need(bool(eligible) and not a.project.exists() and not a.project.is_symlink() and a.project.parent.is_dir(),"project_scope")
    for d in ("Assets/Editor","Packages","ProjectSettings"):(a.project/d).mkdir(parents=True,exist_ok=False)
    for row in eligible:
        for arm in row["arms"]:(a.project/"Assets"/("P05Pragma%d_%d.shader"%(row["index"],arm))).write_text(shader(row,arm),encoding="utf-8")
    raw=json.dumps({"passes":eligible},sort_keys=True,separators=(",",":")).encode()
    (a.project/"GTKeywordRequests.json").write_bytes(raw)
    shutil.copyfile(EDITOR,a.project/"Assets/Editor/P05SecondEngineBundleProbe.cs")
    (a.project/"Packages/manifest.json").write_text('{"dependencies":{}}\n')
    (a.project/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    return dict(status="STAGED_P05_SECOND_ENGINE_BUNDLE",source_exact_pairs=COUNTS,source_orphans=ORPHANS,source_keyword_universe_sizes=SIZES,source_pass_modes=MODES,source_stage_slots=74,source_unique_programs=58,
        common_orphan_bit_is_instancing=is_instancing,common_orphan_bit_is_public=is_public,pass_population=[{k:v for k,v in r.items() if k not in ("names","paired","projected")} for r in requests],
        authored_shader_count=sum(len(r["arms"]) for r in eligible),expected_instanced_materials=sum(len(r["arms"]) for r in eligible if r["instancing_bit_present"]),request_sha256=prior.sha(raw),source_original_programs_staged=False,original_private_names_staged=False,production=False,game=False,device=False,XAPK=False)

def classify(sets,req):
    names=req["names"];u=set(names);paired=set(req["paired"]);projected=set(req["projected"])
    masks={sum(1<<i for i,n in enumerate(names) if n in key) for key in sets}
    exact={sum(1<<i for i,n in enumerate(names) if n in key) for key in sets if key<=u}
    return dict(full_keyword_sets=len(sets),projected_masks=len(masks),exact_source_universe_masks=len(exact),sets_with_extra_keywords=sum(not key<=u for key in sets),
        paired_present=len(masks&paired),projected_present=len(masks&projected),paired_exact=len(exact&paired),projected_exact=len(exact&projected),
        paired_missing=len(paired-masks),projected_missing=len(projected-masks),outside_source_projected=len(masks-paired-projected),outside_source_exact=len(exact-paired-projected))
def selftest():
    previous()
    names=list(sorted(prior.PUBLIC))[:9]
    row={"pass":1,"keyword_universe":[{"name":n} for n in names],"routes":[{"enabled":[n for i,n in enumerate(names) if m&(1<<i)]} for m in range(13)],"unmatched_vertex_keywords":[]}
    r=request(row);assert r["eligible"] and r["arms"]==[0,1,2] and "multi_compile_fwdadd_fullshadows" in shader(r,1) and "#pragma multi_compile_fwdadd\n" in shader(r,2)
    row["keyword_universe"][-1]["name"]="PRIVATE_FIXTURE"
    r=request(row);assert not r["eligible"] and "names" not in r
    x=classify({frozenset(["A"]),frozenset(["A","EXTRA"])},{"names":["A"],"paired":[1],"projected":[]})
    assert x["paired_exact"]==1 and x["sets_with_extra_keywords"]==1
    print("GT_P05_SECOND_ENGINE_BUNDLE_CONTROLS_PASS")
def verify(a):
    import UnityPy
    stage=json.loads(a.staged.read_text());previous()
    need(stage["status"]=="STAGED_P05_SECOND_ENGINE_BUNDLE","stage_receipt")
    raw=(a.project/"GTKeywordRequests.json").read_bytes();need(prior.sha(raw)==stage["request_sha256"],"request_sha")
    req=json.loads(raw)["passes"];need(len(req)==sum(r["eligible"] for r in stage["pass_population"]),"request_population")
    u=json.loads((a.project/"ProbeResults/gt-engine-bundle-editor.json").read_text())
    p=a.project/"ProbeResults/Private/gt-engine-pragmas"
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=256*1024*1024 and a.decoder.is_file(),"bundle_path")
    blob=p.read_bytes()
    need(u["unityVersion"]=="2021.3.45f2" and u["androidVulkanOnly"] and u["complete"] and u["shaderCount"]==u["defaultMaterials"]==stage["authored_shader_count"] and u["errors"]==0 and u["instancedMaterials"]==stage["expected_instanced_materials"] and u["bundleSha256"]==prior.sha(blob) and u["requestSha256"]==prior.sha(raw) and not u["variantCollectionCreated"],"editor_receipt")
    env=UnityPy.load(blob)
    trees={}
    for obj in env.objects:
        if obj.type.name!="Shader":continue
        t=obj.read_typetree();n=t["m_ParsedForm"]["m_Name"]
        if n.startswith("Hidden/GT/P05Pragma"):
            need(n not in trees,"duplicate_shader")
            trees[n]=t
    need(len(trees)==stage["authored_shader_count"],"shader_population")
    results=[]
    for r in req:
        for arm in r["arms"]:
            n="Hidden/GT/P05Pragma%d_%d"%(r["index"],arm)
            t=trees[n];parsed=t["m_ParsedForm"];names=parsed["m_KeywordNames"]
            need(len(names)==len(set(names)) and len(names)<=256 and list(t["platforms"])==[18],"bundle_shader_table")
            subs=parsed["m_SubShaders"];need(len(subs)==1 and len(subs[0]["m_Passes"])==1,"pass_topology")
            item=subs[0]["m_Passes"][0];need(item["m_Type"]==0 and mode_of(item["m_State"])==(MODES[r["index"]] if arm else "Untagged"),"pass_mode")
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
            results.append(dict(pass_index=r["index"],arm=arm,combined_fragment_table=combined,
                serialized_rows=counts,rows_without_required_execution_model=unknown,decoded_blob_count=len(cache),
                vertex=classify(sets["vs"],r),fragment=classify(sets["fs"],r),both_stages=classify(both,r)))
    return dict(status="OBSERVED_P05_SECOND_ENGINE_BUNDLE_MASKS",source_stage=stage,unity_version=u["unityVersion"],android_vulkan_only=True,authored_shader_count=len(trees),default_material_count=u["defaultMaterials"],instanced_material_count=u["instancedMaterials"],bundle_sha256=prior.sha(blob),observations=results,forced_variant_collection=False,original_shader_binary_compiled_here=False,original_stage_sharing_verified=False,original_runtime_keyword_mapping_verified=False,original_keyword_scope_verified=False,production=False,game=False,device=False,XAPK=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.project.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-second-engine-bundle-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        named.write_json(a.out,q)
        print("GT_P05_SECOND_ENGINE_BUNDLE_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"prior_receipt","prior_scope","exact_source_stage_replay","stage_receipt","request_sha","request_population","bundle_path","editor_receipt","duplicate_shader","shader_population","bundle_shader_table","pass_topology","pass_mode","vulkan_platform","missing_vertex_rows","row_budget","keyword_indices","blob_index","paths"}
        print("GT_P05_SECOND_ENGINE_BUNDLE_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
