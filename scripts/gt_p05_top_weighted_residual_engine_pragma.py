#!/usr/bin/env python3
"""Source-selected public keyword lattice, observed via authored Unity compiler markers.
No original program, private keyword or original Material is placed in Unity.
"""
import argparse,contextlib,hashlib,json,shutil
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_weighted_residual_translation as base
from scripts import gt_p05_top_weighted_residual_named_routes as named
from scripts import gt_original_921_all_variants as av
from scripts import gt_original_921_keyword_routes as kr
from scripts.w1_recover_depth_passes import variant_key
from tools.gt_top_engine_orphan_routes import audit as orphan
need=base.need
MAT=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-top-weighted-residual-same-export-material-actual-49084754602.json")
ORPH=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-top-weighted-residual-orphan-projection-actual-49085707588.json")
EDITOR=Path("android-port/Experiments/GT/Editor/P05EnginePragmaProbe.cs")
PUBLIC=frozenset("DIRECTIONAL POINT SPOT POINT_COOKIE DIRECTIONAL_COOKIE LIGHTPROBE_SH LIGHTMAP_ON DIRLIGHTMAP_COMBINED DYNAMICLIGHTMAP_ON LIGHTMAP_SHADOW_MIXING SHADOWS_SHADOWMASK SHADOWS_SCREEN SHADOWS_DEPTH SHADOWS_CUBE SHADOWS_SOFT VERTEXLIGHT_ON INSTANCING_ON UNITY_HDR_ON FOG_LINEAR FOG_EXP FOG_EXP2".split())
MODES=["ForwardBase","ForwardAdd","Deferred"]
COUNTS=[8,5,8]
ORPHANS=[8,0,0]
PRAGMAS=["multi_compile_fwdbase","multi_compile_fwdadd_fullshadows","multi_compile_prepassfinal"]
def sha(raw):return hashlib.sha256(raw).hexdigest()
def previous():
    m=json.loads(MAT.read_text());o=json.loads(ORPH.read_text())
    need(m["run"]==49084754602 and o["run"]==49085707588 and all(x["conclusion"]=="success" and x["independent_aggregate_pass"] and x["cleanup_pass"] for x in (m,o)),"previous_receipts")
    a,b=m["observed"],o["observed"]
    need(a["selected_serialized_keyword_pass_parity"]==3 and a["exact_same_raw_export_shader48_guid_verified"] and a["material_keyword_lane_totals"]=={"valid_keyword":0,"invalid_keyword":3,"disabled_pass":0} and b["explicit_candidate_pairs_compiled"]==8 and b["one_to_one_eight_fragment_projection"] and b["raw_distinct_unlinked_fragment_programs"]==0 and not b["original_stage_sharing_verified"],"previous_scope")
    return a,b
def request(row):
    names=[x["name"] for x in row["keyword_universe"]]
    p=row["pass"];need(len(names)==[5,5,3][p] and len(set(names))==len(names),"source_keyword_population")
    universe=set(names)
    def mask(keys):
        need(set(keys)<=universe and len(keys)==len(set(keys)),"source_route_set")
        return sum(1<<i for i,n in enumerate(names) if n in keys)
    paired=sorted(mask(x["enabled"]) for x in row["routes"])
    projected=sorted(mask(x) for x in row["unmatched_vertex_keywords"])
    need(len(paired)==COUNTS[p] and len(projected)==ORPHANS[p] and len(set(paired+projected))==len(paired)+len(projected),"source_route_partition")
    # Never send original private names to Unity/logs; skip any unknown pass.
    eligible=universe<=PUBLIC
    out=dict(index=p,eligible=eligible,keyword_count=len(names),public_keyword_count=len(universe&PUBLIC),paired_count=len(paired),projected_count=len(projected),instancing_bit_present="INSTANCING_ON" in names)
    if eligible:out.update(names=names,paired=paired,projected=projected)
    return out
def shader(name,req,engine):
    p=req["index"];names=req["names"]
    need(req["eligible"] and set(names)<=PUBLIC and len(names)<=5,"public_only_shader")
    lines=['Shader "Hidden/GT/'+name+'" {','SubShader { Pass {']
    if engine:lines.append('Tags { "LightMode"="'+MODES[p]+'" }')
    lines+=["HLSLPROGRAM","#pragma target 3.5","#pragma vertex vert_img","#pragma fragment frag"]
    if engine:
        lines+=["#pragma "+PRAGMAS[p]]
        if req["instancing_bit_present"]:lines.append("#pragma multi_compile_instancing")
    else:lines+=["#pragma multi_compile __ "+n for n in names]
    lines+=['#include "UnityCG.cginc"']
    for i,n in enumerate(names):
        lines += ["#if defined("+n+")","float gt_kw_bit_%d_1(){return 1.0;}"%i,"#define GT_KW_%d gt_kw_bit_%d_1()"%(i,i),"#else","float gt_kw_bit_%d_0(){return 0.0;}"%i,"#define GT_KW_%d gt_kw_bit_%d_0()"%(i,i),"#endif"]
    lines += ["float4 frag(v2f_img i):SV_Target {return float4(("+ "+".join("GT_KW_%d"%i for i in range(len(names)))+")/8.0,0,0,1);}", "ENDHLSL","} } Fallback Off","}"]
    return "\n".join(lines)+"\n"
def selftest():
    previous()
    row={"pass":0,"keyword_universe":[{"name":n} for n in ("DIRECTIONAL","LIGHTPROBE_SH","SHADOWS_SCREEN","VERTEXLIGHT_ON","INSTANCING_ON")],"routes":[{"enabled":[n for i,n in enumerate(("DIRECTIONAL","LIGHTPROBE_SH","SHADOWS_SCREEN","VERTEXLIGHT_ON")) if m&(1<<i)]} for m in range(8)],"unmatched_vertex_keywords":[["INSTANCING_ON"]+[n for i,n in enumerate(("DIRECTIONAL","LIGHTPROBE_SH","SHADOWS_SCREEN","VERTEXLIGHT_ON")) if m&(1<<i)] for m in range(8)]}
    q=request(row);assert q["eligible"] and len(q["paired"])==8 and len(q["projected"])==8 and "#pragma multi_compile_fwdbase" in shader("Fixture",q,True)
    row["keyword_universe"][4]["name"]="PRIVATE_FIXTURE"
    row["unmatched_vertex_keywords"]=[["PRIVATE_FIXTURE" if x=="INSTANCING_ON" else x for x in r] for r in row["unmatched_vertex_keywords"]]
    q=request(row);assert not q["eligible"] and "names" not in q
    print("GT_P05_ENGINE_PRAGMA_CONTROLS_PASS")
def stage(a):
    previous();cap={}
    def analyze(tree,private):
        parsed=tree["m_ParsedForm"];pc=base.pc
        ts=[pc.records(parts) for p,parts in pc.decoded_platforms(tree) if p==4]
        need(len(ts)==1,"source_table")
        pairs,orphans,passes,distinct=av.enumerate_all(parsed,ts[0],variants=pc.stage_variants,permutation=variant_key,linker=pc.linked_program,topology=(3,21,8,36))
        need(list(named.source_modes(passes))==MODES and parsed["m_KeywordFlags"]==[0]*25,"source_topology")
        packet,stats=kr.keyword_routes(parsed,pairs,orphans,passes)
        need(stats["source_exact_keyword_routes_by_pass"]==COUNTS and stats["source_unmatched_vertex_keyword_sets_by_pass"]==ORPHANS,"source_routes")
        projection=[orphan.projection(o,pairs,parsed["m_KeywordNames"]) for o in orphans]
        need(len(projection)==8 and all(q["kind"]=="unique_one_bit_subset" for q in projection) and len({q["removed"] for q in projection})==1,"orphan_projection_replay")
        bit=next(iter(projection[0]["removed"]))
        cap["requests"]=[request(r) for r in packet]
        cap["common_orphan_bit_is_instancing"]=bit== "INSTANCING_ON"
        cap["common_orphan_bit_is_public"]=bit in PUBLIC
        return dict(source_unique_programs=36,source_stage_slots=50)
    with patch.object(base,"translate_tree",side_effect=analyze):r=base.actual(a)
    need(r["exact_priority_replay"] and r["original_source_unchanged"] and r["source_candidate"]["scene_slots"]==10721,"source_replay")
    need(not a.project.exists() and not a.project.is_symlink() and a.project.parent.is_dir(),"project_path")
    for d in ("Assets/Editor","Packages","ProjectSettings"):(a.project/d).mkdir(parents=True,exist_ok=False)
    req=cap["requests"];packet={"passes":[x for x in req if x["eligible"]]}
    for row in packet["passes"]:
        for arm in (0,1):
            name="P05Pragma%d_%d"%(row["index"],arm)
            (a.project/"Assets"/(name+".shader")).write_text(shader(name,row,arm==1),encoding="utf-8")
    raw=json.dumps(packet,sort_keys=True,separators=(",",":")).encode()
    (a.project/"GTKeywordRequests.json").write_bytes(raw)
    shutil.copyfile(EDITOR,a.project/"Assets/Editor/P05EnginePragmaProbe.cs")
    (a.project/"Packages/manifest.json").write_text('{"dependencies":{}}\n')
    (a.project/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    return dict(status="STAGED_P05_SOURCE_SELECTED_PUBLIC_KEYWORD_CONTROLS",source_exact_pairs=COUNTS,source_orphans=ORPHANS,source_unique_programs=36,source_stage_slots=50,source_scene_slots=10721,source_keyword_flags={"0":25},common_orphan_bit_is_instancing=cap["common_orphan_bit_is_instancing"],common_orphan_bit_is_public=cap["common_orphan_bit_is_public"],pass_population=[{k:v for k,v in x.items() if k not in ("names","paired","projected")} for x in req],request_sha256=sha(raw),expected_compiler_rows=sum(2*(1<<len(x["names"])) for x in packet["passes"]),source_original_programs_staged=False,original_source_unchanged=True,original_private_names_staged=False,production=False,game=False,device=False,XAPK=False)
def verify(a):
    stage=json.loads(a.staged.read_text())
    raw=(a.project/"GTKeywordRequests.json").read_bytes();need(sha(raw)==stage["request_sha256"],"request_sha")
    packet=json.loads(raw);u=json.loads((a.project/"ProbeResults/gt-pragma-editor-private.json").read_text())
    need(u["unityVersion"]=="2021.3.45f2" and u["requestSha256"]==stage["request_sha256"] and u["androidVulkanOnly"] and u["complete"],"editor_receipt")
    rows=u["rows"];need(len(rows)==stage["expected_compiler_rows"],"compiler_population")
    by={}
    for r in rows:
        key=(r["passIndex"],r["arm"],r["mask"]);need(key not in by,"duplicate_compiler_row");by[key]=r
    def passed(r):
        return r["preprocessSuccess"] and r["markerComplete"] and r["markerExact"] and r["observedMask"]==r["mask"] and r["compileSuccess"] and r["nonemptyBinary"] and not r["errors"] and not r["exception"] and not r["importError"]
    results=[]
    for p in packet["passes"]:
        n=1<<len(p["names"]);paired=set(p["paired"]);projected=set(p["projected"]);allkeys=set(range(n))
        arms=[]
        for arm in (0,1):
            exact={i for i in range(n) if passed(by.pop((p["index"],arm,i)))}
            arms.append(dict(arm="explicit_untagged" if arm==0 else "engine_tagged",requested=n,exact=len(exact),paired_exact=len(exact&paired),projected_exact=len(exact&projected),outside_source_exact=len(exact&(allkeys-paired-projected)),paired_missing=len(paired-exact),projected_missing=len(projected-exact)))
        results.append(dict(pass_index=p["index"],source_paired=len(paired),source_projected=len(projected),arms=arms))
    need(not by,"unexpected_compiler_row")
    return dict(status="OBSERVED_P05_SOURCE_SELECTED_PUBLIC_ENGINE_PRAGMA",source_stage=stage,unity_version=u["unityVersion"],compiler_rows=len(rows),pass_results=results,all_source_passes_public=len(results)==3,authored_marker_shader_only=True,original_shader_binary_compiled_here=False,original_runtime_keyword_mapping_verified=False,original_stage_sharing_verified=False,original_keyword_scope_verified=False,production=False,game=False,device=False,XAPK=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.project.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-engine-pragma-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        named.write_json(a.out,q)
        print("GT_P05_ENGINE_PRAGMA_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        safe={"previous_receipts","previous_scope","source_table","source_topology","source_routes","orphan_projection_replay","source_replay","project_path","public_only_shader","source_keyword_population","source_route_partition","source_route_set","request_sha","editor_receipt","compiler_population","duplicate_compiler_row","unexpected_compiler_row","paths"}
        print("GT_P05_ENGINE_PRAGMA_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in safe else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
