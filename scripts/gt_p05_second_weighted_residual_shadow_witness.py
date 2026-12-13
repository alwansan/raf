#!/usr/bin/env python3
"""Resolve rank-two orphan index classification and observe actual ShadowCaster masks.
Private source keyword comparison stays outside Unity; one authored alias control.
No original shader bodies, unknown source names, material payloads or player.
"""
import argparse,contextlib,json,os,shutil
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_second_weighted_residual_engine_bundle as base
from scripts import gt_p05_top_weighted_residual_engine_pragma as public
from scripts import gt_p05_second_weighted_residual_translation as second
from scripts import gt_p05_second_weighted_residual_named_pairs as pair
from scripts import gt_p05_second_weighted_residual_route_audit as audit
from scripts import gt_original_921_all_variants as av
from scripts import gt_original_921_keyword_routes as kr
from scripts import gt_verify_921_shader_bundle as bundle
from scripts.w1_recover_depth_passes import variant_key,stage_variants
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from scripts.gt_keyword_candidate_plan import mode_of
from tools.gt_top_engine_orphan_routes import audit as independent

need=second.need
sha=public.sha
ALIAS="GT_SHADOW_UNKNOWN_CONTROL"
RECEIPT=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-second-weighted-residual-engine-bundle-actual-49102431485.json")
EDITOR=Path("android-port/Experiments/GT/Editor/P05SecondShadowWitnessProbe.cs")

def previous():
    r=json.loads(RECEIPT.read_text());q=r["observed"];s=q["source_stage"]
    need(r["run"]==49102431485 and r["head"]=="edca68f4b4d2bfa4b7356942f99f5dd450cfe2c9" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["observed_report_preserved"],"prior_receipt")
    need(s["source_exact_pairs"]==[8,13,8,4] and s["source_orphans"]==[8,0,0,0] and s["source_keyword_universe_sizes"]==[5,9,3,4] and not s["pass_population"][3]["eligible"] and s["pass_population"][3]["public_keyword_count"]==3 and r["known_reporting_defect"]["corrected_actual_classification_pending"],"prior_scope")
    a={(x["pass_index"],x["arm"]):x["both_stages"] for x in q["observations"]}
    need(len(a)==7 and [a[k]["paired_exact"] for k in ((0,1),(1,1),(1,2),(2,1))]==[8,13,5,8] and a[(0,1)]["projected_exact"]==8 and all(a[k]["outside_source_exact"]==0 for k in ((0,1),(1,1),(1,2),(2,1))),"prior_masks")
    return s

def classify_bit(indices,names):
    need(len(indices)==1,"bit_count");i=next(iter(indices))
    need(type(i) is int and 0<=i<len(names) and type(names[i]) is str,"bit_index")
    name=names[i]
    return name,dict(common_orphan_bit_is_public=name in public.PUBLIC,common_orphan_bit_is_instancing=name=="INSTANCING_ON")

def shadow_shader(names,arm):
    need(len(names)==4 and names.count(ALIAS)==1 and all(n in public.PUBLIC or n==ALIAS for n in names),"public_alias_scope")
    lines=['Shader "Hidden/GT/P05Pragma3_%d" {'%arm,'SubShader { Pass {']
    if arm:lines.append('Tags { "LightMode"="ShadowCaster" }')
    lines+=["HLSLPROGRAM","#pragma target 3.5","#pragma vertex vert_img","#pragma fragment frag"]
    if arm:
        lines+=["#pragma multi_compile_shadowcaster"]
        if "INSTANCING_ON" in names:lines.append("#pragma multi_compile_instancing")
    else:lines+=["#pragma multi_compile __ "+n for n in names]
    lines+=['#include "UnityCG.cginc"']
    for i,n in enumerate(names):
        lines+=["#if defined("+n+")","#define GT_KW_%d 1.0"%i,"#else","#define GT_KW_%d 0.0"%i,"#endif"]
    lines+=["float4 frag(v2f_img i):SV_Target {return float4(("+ "+".join("GT_KW_%d*%.1f"%(i,1<<i) for i in range(4))+")/16.0,0,0,1);}", "ENDHLSL","} } Fallback Off","}"]
    return "\n".join(lines)+"\n"

def stage(a):
    old=previous();saved=[]
    def source(tree,private):
        q=audit.audit_tree(tree,private);p=pair.prior()
        need(all(p[k]==v for k,v in q.items()),"route_replay")
        pc=second.pc;parsed=tree["m_ParsedForm"];names=parsed["m_KeywordNames"]
        tables=[pc.records(s) for platform,s in pc.decoded_platforms(tree) if platform==4]
        need(len(tables)==1,"table")
        exact,orphans,passes,distinct=av.enumerate_all(parsed,tables[0],variants=pc.stage_variants,permutation=variant_key,linker=pc.linked_program,topology=(4,33,8,58))
        packet,stats=kr.keyword_routes(parsed,exact,orphans,passes)
        need(stats["source_exact_keyword_routes_by_pass"]==[8,13,8,4] and stats["source_unmatched_vertex_keyword_sets_by_pass"]==[8,0,0,0] and stats["source_keyword_universe_size_by_pass"]==[5,9,3,4] and [mode_of(x["original_state"]) for x in passes]==["ForwardBase","ForwardAdd","Deferred","ShadowCaster"],"topology")
        # Independently check index-based nearest route against name-based subset.
        bits=[]
        for o in orphans:
            p,idx=pair.choose(o,exact,names,distinct)
            bit,classification=classify_bit(idx,names)
            z=independent.projection(o,exact,names)
            need(z["kind"]=="unique_one_bit_subset" and z["removed"]=={bit} and z["candidate"]["fs"] is p["fs"],"independent_projection")
            bits.append(bit)
        need(len(bits)==8 and len(set(bits))==1 and bits[0] in public.PUBLIC,"common_public_bit")
        r=packet[3];universe=[x["name"] for x in r["keyword_universe"]]
        unknown=set(universe)-public.PUBLIC
        need(len(universe)==4 and len(set(universe))==4 and len(unknown)==1 and "INSTANCING_ON" in universe and len(r["routes"])==4 and not r["unmatched_vertex_keywords"] and ALIAS not in names,"shadow_scope")
        key=next(iter(unknown));mask=lambda keys:sum(1<<i for i,n in enumerate(universe) if n in keys)
        source_masks=sorted(mask(x["enabled"]) for x in r["routes"])
        need(len(set(source_masks))==4,"shadow_masks")
        neutral=[ALIAS if n==key else n for n in universe]
        saved.append((dict(names=universe,paired=source_masks,projected=[],unknown=key),neutral,classification))
        return dict(source_stage_slots=74,source_unique_programs=58)
    with patch.object(second,"translate_tree",side_effect=source):q=second.actual(a)
    need(q["exact_priority_replay"] and q["original_source_unchanged"] and q["source_candidate"]["scene_slots"]==1772 and len(saved)==1,"source_replay")
    comparison,names,classification=saved[0]
    need(not a.project.exists() and not a.project.is_symlink() and a.project.parent.is_dir() and a.comparison.is_absolute() and not a.comparison.exists() and not a.comparison.is_relative_to(a.project) and not a.comparison.is_relative_to(a.work),"paths")
    private=json.dumps(comparison,sort_keys=True,separators=(",",":")).encode()
    fd=os.open(a.comparison,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"wb") as f:f.write(private)
    for d in ("Assets/Editor","Packages","ProjectSettings"):(a.project/d).mkdir(parents=True,exist_ok=False)
    for arm in (0,1):
        text=shadow_shader(names,arm)
        need(comparison["unknown"] not in text,"unknown_staged")
        (a.project/"Assets"/("P05Pragma3_%d.shader"%arm)).write_text(text,encoding="utf-8")
    raw=json.dumps({"passes":[dict(index=3,names=names,paired=[],projected=[],arms=[0,1])]},sort_keys=True,separators=(",",":")).encode()
    need(comparison["unknown"].encode() not in raw,"unknown_staged")
    (a.project/"GTKeywordRequests.json").write_bytes(raw)
    shutil.copyfile(EDITOR,a.project/"Assets/Editor/P05SecondShadowWitnessProbe.cs")
    (a.project/"Packages/manifest.json").write_text('{"dependencies":{}}\n')
    (a.project/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    return dict(status="STAGED_P05_SECOND_SHADOW_WITNESS",prior_run=49102431485,source_route_replay=True,source_exact_pairs=4,source_keyword_count=4,source_public_keyword_count=3,source_unknown_keyword_count=1,corrected_index_to_name_classification=classification,independent_projection_agrees=True,
        authored_shader_count=2,expected_instanced_materials=2,request_sha256=sha(raw),comparison_sha256=sha(private),unknown_original_keyword_staged=False,original_programs_staged=False,production=False,game=False,device=False,XAPK=False)

def verify(a):
    import UnityPy
    previous();st=json.loads(a.staged.read_text())
    need(st["status"]=="STAGED_P05_SECOND_SHADOW_WITNESS" and st["independent_projection_agrees"] and st["corrected_index_to_name_classification"]["common_orphan_bit_is_public"],"stage_receipt")
    need(a.comparison.is_file() and not a.comparison.is_symlink() and a.comparison.stat().st_size<=16384 and not a.comparison.is_relative_to(a.project),"private_comparison")
    c=a.comparison.read_bytes();raw=(a.project/"GTKeywordRequests.json").read_bytes()
    need(sha(c)==st["comparison_sha256"] and sha(raw)==st["request_sha256"],"request_sha")
    req=json.loads(c);unknown=req["unknown"];names=req["names"]
    neutral=json.loads(raw)["passes"][0]["names"]
    need(neutral==[ALIAS if n==unknown else n for n in names] and set(names)-public.PUBLIC=={unknown} and len(req["paired"])==4,"comparison_scope")
    u=json.loads((a.project/"ProbeResults/gt-engine-bundle-editor.json").read_text())
    data=(a.project/"ProbeResults/Private/gt-engine-pragmas").read_bytes()
    need(0<len(data)<=256*1024*1024 and u["unityVersion"]=="2021.3.45f2" and u["androidVulkanOnly"] and u["complete"] and u["errors"]==0 and u["shaderCount"]==u["defaultMaterials"]==u["instancedMaterials"]==2 and u["bundleSha256"]==sha(data) and u["requestSha256"]==sha(raw) and not u["variantCollectionCreated"],"editor_receipt")
    trees={}
    for o in UnityPy.load(data).objects:
        if o.type.name!="Shader":continue
        t=o.read_typetree();n=t["m_ParsedForm"]["m_Name"]
        if n.startswith("Hidden/GT/P05Pragma"):
            need(n not in trees,"duplicate_shader");trees[n]=t
    need(set(trees)=={"Hidden/GT/P05Pragma3_0","Hidden/GT/P05Pragma3_1"},"shader_population")
    observations=[]
    for arm in (0,1):
        t=trees["Hidden/GT/P05Pragma3_%d"%arm];parsed=t["m_ParsedForm"];kn=parsed["m_KeywordNames"]
        subs=parsed["m_SubShaders"];need(len(kn)==len(set(kn)) and len(kn)<=256 and list(t["platforms"])==[18] and len(subs)==1 and len(subs[0]["m_Passes"])==1,"shader_table")
        item=subs[0]["m_Passes"][0];need(item["m_Type"]==0 and mode_of(item["m_State"])==("ShadowCaster" if arm else "Untagged"),"pass_mode")
        [(platform,segments)]=list(decoded_platforms(t));need(platform==18,"platform")
        entries=records(segments);cache={};sets={};missing={}
        vs=stage_variants(item["progVertex"]);fs=stage_variants(item["progFragment"]);need(bool(vs),"vertex_rows")
        for label,rows,model in (("vs",vs,0),("fs",fs or vs,4)):
            keys=set();missing[label]=0
            for _,_,v in rows:
                i=v["m_KeywordIndices"];ix=v["m_BlobIndex"]
                need(type(i) is list and len(i)==len(set(i)) and all(type(n) is int and 0<=n<len(kn) for n in i) and not v.get("m_GlobalKeywordIndices") and not v.get("m_LocalKeywordIndices") and type(ix) is int and 0<=ix<len(entries),"row_identity")
                if ix not in cache:cache[ix]=bundle.vulkan_execution_models(entries[ix][1],str(a.decoder))
                if model not in cache[ix]:missing[label]+=1;continue
                key=frozenset(kn[n] for n in i)
                # Remap only the authored alias in the synthetic control.
                if not arm:
                    need(unknown not in key,"unknown_in_control")
                    key=frozenset(unknown if n==ALIAS else n for n in key)
                else:need(ALIAS not in key,"alias_in_native")
                keys.add(key)
            sets[label]=keys
        both=sets["vs"]&sets["fs"]
        observations.append(dict(arm=arm,synthetic_alias_control=arm==0,native_original_unknown_keyword_observed=arm==1 and any(unknown in x for x in both),rows_without_required_execution_model=missing,
            vertex=base.classify(sets["vs"],req),fragment=base.classify(sets["fs"],req),both_stages=base.classify(both,req)))
    return dict(status="OBSERVED_P05_SECOND_SHADOW_WITNESS",prior_run=49102431485,source_stage=st,unity_version=u["unityVersion"],android_vulkan_only=True,observations=observations,forced_variant_collection=False,original_shader_binary_compiled_here=False,original_runtime_keyword_mapping_verified=False,original_stage_sharing_verified=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous()
    assert classify_bit({1},["DIRECTIONAL","INSTANCING_ON"])[1]==dict(common_orphan_bit_is_public=True,common_orphan_bit_is_instancing=True)
    assert classify_bit({0},["PRIVATE_FIXTURE"])[1]==dict(common_orphan_bit_is_public=False,common_orphan_bit_is_instancing=False)
    for x in ({-1},{True},{"1"},{0,1}):
        try:classify_bit(x,["A","B"])
        except ValueError:pass
        else:raise AssertionError("invalid bit index")
    names=["SHADOWS_DEPTH","SHADOWS_CUBE","INSTANCING_ON",ALIAS]
    assert "#pragma multi_compile_shadowcaster" in shadow_shader(names,1) and "#pragma multi_compile __ "+ALIAS in shadow_shader(names,0)
    print("GT_P05_SECOND_SHADOW_WITNESS_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder","comparison"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.project.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-second-shadow-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_SECOND_SHADOW_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"prior_receipt","prior_scope","prior_masks","bit_count","bit_index","public_alias_scope","route_replay","table","topology","independent_projection","common_public_bit","shadow_scope","shadow_masks","source_replay","paths","unknown_staged","stage_receipt","private_comparison","request_sha","comparison_scope","editor_receipt","duplicate_shader","shader_population","shader_table","pass_mode","platform","vertex_rows","row_identity","unknown_in_control","alias_in_native"}
        print("GT_P05_SECOND_SHADOW_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
