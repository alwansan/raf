#!/usr/bin/env python3
"""Rank-sixteen original-name Untagged pass versus neutral name-only
control, same privately reconstructed stage bodies, isolated Android Vulkan.
No original runtime mapping, material admission, player or production install.
"""
import argparse,contextlib,json,re,shutil,tempfile
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_sixteenth_weighted_residual_translation_routes as sixteenth
from scripts import gt_p05_sixteenth_weighted_residual_named_pairs as named
from scripts import gt_p05_second_weighted_residual_translation as second
from scripts import gt_p05_second_weighted_residual_unity_pairs as prior
from scripts import gt_p05_top_weighted_residual_native_routes as helper
from scripts import gt_original_921_all_variants as av
from scripts import gt_original_921_keyword_routes as kr
from scripts import gt_original_921_shaderlab as sl
from scripts.gt_translate_next_remaining_23_shader48 import original_range_contract_safe_census
from scripts.w1_recover_depth_passes import variant_key
from scripts.gt_keyword_candidate_plan import mode_of
from scripts.restore_builtin_shaders import exported_shader_identity
from tools.gt_top_engine_orphan_routes.audit import keywords

need=sixteenth.need
sha=prior.sha
EXACT=[1]
COUNTS=[1]
MODES=["Untagged"]
CONTROL="Hidden/GT/P05SixteenthNameControl"
EDITOR=Path("android-port/Experiments/GT/Editor/P05SixteenthUnityUntaggedProbe.cs")
PROOF=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-sixteenth-weighted-residual-named-pairs-actual-49193344206.json")

def previous():
    translation=named.prior()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49193344206 and r["head"]=="c0a5ae353315ef50d991d72867b55db24a74d772" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"],"named_receipt")
    need(q["rank"]==16 and q["source_candidate"]==translation["source_candidate"] and q["exact_rank16_translation_route_replay"] and q["all_candidate_pairs_compiled"] and q["source_exact_pairs_by_pass"]==EXACT and q["source_pass_modes"]==MODES and q["summary"]["exact"]["compiled_pairs"]==1 and q["summary"]["projected"]["tested"]==0 and not q["common_removed_keyword"] and q["distinct_projected_fragment_routes"]==q["distinct_projected_fragment_programs"]==0 and q["keyword_universe_sizes"]==[0] and q["anonymous_pair_results"][0]["named_offsets"]==45,"named_scope")
    return translation,q

def single_block(body,keys):
    need(type(body) is str and bool(body) and keys==[[]],"single_empty_route")
    route=kr.routed_stage([dict(enabled=[],program=0)],[],{0:body})
    need(route.startswith("#if 1\n") and route.count("#error Unmapped_original_keyword_set")==1,"route_guard")
    return "\n".join(["HLSLPROGRAM","#pragma target 5.0","#pragma vertex gt_vs_main","#pragma fragment gt_fs_main","#pragma use_dxc vulkan",route,"ENDHLSL"])

def wrappers(layout,parsed,exact,orphans,bodies,private):
    name=parsed["m_Name"]
    need(type(name) is str and bool(name) and name!=CONTROL and exported_shader_identity(layout)==name and re.fullmatch(r'[^"\\\x00-\x1f\x7f]+',name) is not None,"source_name")
    need(len(exact)==1 and not orphans and len(bodies)==1 and len(bodies[0])==1,"exact_population")
    pair=exact[0]
    need(not keywords(pair["vs"],parsed["m_KeywordNames"]) and not keywords(pair["fs"],parsed["m_KeywordNames"]),"single_empty_route")
    parts=layout.split("// Original stage programs attach here")
    need(len(parts)==2,"layout")
    native=parts[0]+single_block(bodies[0][0],[[]])+parts[1]
    control,n=re.subn(r'(?m)^Shader "[^"\n]+" \{[ \t]*$',lambda _: 'Shader "'+CONTROL+'" {',native)
    need(n==1 and exported_shader_identity(native)==name and exported_shader_identity(control)==CONTROL,"wrapper")
    need(control.replace('Shader "'+CONTROL+'" {','Shader "'+name+'" {',1)==native and native.count("#error Unmapped_original_keyword_set")==1,"name_only")
    need(not re.search(r"(?m)^\s*#\s*pragma\s+(multi_compile|shader_feature|dynamic_branch)\w*",native),"single_empty_route")
    sl.verify_entrypoints(native,private,routes=[[[]]])
    sl.verify_entrypoints(control,private,routes=[[[]]])
    return [native.encode(),control.encode()],[[[]]]

def stage(a):
    translation,admitted=previous();saved=[];original=sixteenth.audit_tree
    def capture(tree,translated):
        need(all(translation[k]==v for k,v in translated.items()),"translation_replay")
        routes=original(tree,translated);need(routes==translation["route_audit"],"route_replay")
        private=a.work/"private-translation"
        pc=second.pc;parsed=tree["m_ParsedForm"]
        tables=[pc.records(s) for platform,s in pc.decoded_platforms(tree) if platform==4]
        need(len(tables)==1,"table")
        table=tables[0]
        exact,orphans,passes,distinct=av.enumerate_all(parsed,table,variants=pc.stage_variants,permutation=variant_key,linker=pc.linked_program,topology=(1,1,0,2))
        need([p["matched_pairs"] for p in passes]==EXACT and [p["unmatched_vertex"] for p in passes]==[0] and [mode_of(p["original_state"]) for p in passes]==MODES,"source_topology")
        folders={key:path.name for key,path in named.directory_map(tree,private,distinct).items()}
        counts=av.stage_parameter_records(exact,orphans,passes,table,private,folders)
        need(counts["original_variant_stages_with_parameter_records"]==2 and counts["resource_rebound_stages_verified_spirv_identical_excluding_debug"]==2 and counts["named_constant_buffer_candidate_stages_vulkan11_valid"]==2 and counts["distinct_original_parameter_blobs"]==2 and counts["named_constant_buffer_reflected_offsets_verified"]==45,"named_population")
        stage_rows=json.loads((private/"original-private-parameter-records.json").read_text())["stage_records"]
        need(len(stage_rows)==2,"stage_rows")
        def converted(v):return dict(v,program_ref=folders[v["program_ref"]])
        rows=[[] for _ in MODES]
        for i,p in enumerate(exact):
            rows[p["pass"]].append(helper.route_body(private,stage_rows,converted(p["vs"]),converted(p["fs"]),2*i,2*i+1))
        need([len(r) for r in rows]==EXACT,"exact_rows")
        packet,stats=kr.keyword_routes(parsed,exact,orphans,passes)
        need(not orphans and stats["source_keyword_universe_size_by_pass"]==[0] and stats["source_exact_keyword_routes_by_pass"]==[1] and packet[0]["routes"][0]["enabled"]==[],"single_empty_route")
        props=parsed["m_PropInfo"]["m_Props"];ranges=original_range_contract_safe_census(parsed)
        need(ranges["source_original_Range_nonzero_unused_fourth_lane_count"]==ranges["source_original_Range_inverted_lower_upper_count"]==0,"range_contract")
        layout,details=kr.shaderlab_layout(parsed,passes,expected_property_count=len(props),allow_out_of_range_defaults=ranges["source_original_Range_default_outside_lower_upper_count"]>0)
        need(details["original_render_states_serialized"]==1,"layout_states")
        shaders,keys=wrappers(layout,parsed,exact,orphans,rows,private)
        saved.append((shaders,keys,len(props),counts["named_constant_buffer_reflected_offsets_verified"]))
        return routes
    captured_errors=[]
    def classified_capture(tree,translated):
        try:return capture(tree,translated)
        except Exception as e:
            # sixteenth.actual classifies and catches some exceptions. Preserve a
            # bounded, anonymous code before that outer catch can hide it.
            known={"translation_replay","route_replay","table","source_topology","named_population","stage_rows","exact_rows","projection_identity","projection_population","range_contract","layout_states","source_name","single_empty_route","name_only","exact_keyword_pair","exact_population","projected_population","shadow_population","fixed_bit_scope","nonbijective_projection","public_native_scope","public_projection","wrapper","layout","route_population","route_guard","original_921_property_count_drift"}
            captured_errors.append((type(e).__name__,str(e) if str(e) in known else "unclassified"))
            raise
    with patch.object(sixteenth,"audit_tree",side_effect=classified_capture):
        q=sixteenth.actual(a)
    if captured_errors:
        kind,code=captured_errors[0]
        print("GT_P05_SIXTEENTH_NATIVE_STAGE_CLASSIFIED type="+kind+" code="+code)
        raise ValueError("classified_stage_block:"+code)
    need(q==translation and len(saved)==1,"source_replay")
    shaders,keys,props,offsets=saved[0]
    need(not a.project.exists() and not a.project.is_symlink() and a.project.parent.is_dir(),"project")
    for d in ("Assets/Editor","Packages","ProjectSettings"):(a.project/d).mkdir(parents=True,exist_ok=False)
    for i,s in enumerate(shaders):(a.project/("Assets/GTNative%d.shader"%i)).write_bytes(s)
    request=json.dumps(dict(counts=COUNTS,modes=MODES,keys=keys),sort_keys=True,separators=(",",":")).encode()
    (a.project/"GTNativeRequests.json").write_bytes(request)
    shutil.copyfile(EDITOR,a.project/"Assets/Editor/P05SixteenthUnityUntaggedProbe.cs")
    (a.project/"Packages/manifest.json").write_text('{"dependencies":{}}\n')
    (a.project/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    return dict(status="STAGED_P05_SIXTEENTH_NATIVE_ORIGINAL_NAME",prior_named_pairs_run=49193344206,exact_source_translation_route_replay=True,original_source_name_verified=True,name_only_control_same_source_bodies=True,expected_routes=COUNTS,source_exact_pairs=1,source_projected_pairs=0,source_stage_slots=2,source_unique_programs=2,source_properties=props,named_reflected_offsets=offsets,native_pass_count=1,host_entrypoints=2,source_empty_keyword_route=True,no_variant_pragmas=True,shader_sha256=[sha(s) for s in shaders],request_sha256=sha(request),production=False,game=False,device=False,XAPK=False)

def inspect(blob,arm,req,decoder,tmp,names_expected):
    from scripts.w1_recover_depth_passes import stage_variants
    from scripts.w1_recover_graphics_programs import decoded_platforms,records
    import UnityPy
    ts=[o.read_typetree() for o in UnityPy.load(blob).objects if o.type.name=="Shader"]
    ts=[t for t in ts if t["m_ParsedForm"]["m_Name"]==names_expected[arm]]
    need(len(ts)==1 and list(ts[0]["platforms"])==[18],"shader_platform")
    t=ts[0];parsed=t["m_ParsedForm"];names=parsed["m_KeywordNames"]
    need(len(names)==len(set(names)) and len(names)<=256,"keyword_table")
    subs=parsed["m_SubShaders"];need(len(subs)==1 and len(subs[0]["m_Passes"])==1,"pass_count")
    [(plat,segments)]=list(decoded_platforms(t));need(plat==18,"platform")
    entries=records(segments);cache={};observations=[];by={}
    for p,item in enumerate(subs[0]["m_Passes"]):
        need(mode_of(item["m_State"])==MODES[p] and item["m_Type"]==0,"pass_state")
        keys={frozenset(k):i for i,k in enumerate(req["keys"][p])}
        need(len(keys)==COUNTS[p],"key_count")
        vs=stage_variants(item["progVertex"]);fs=stage_variants(item["progFragment"]);need(bool(vs),"vertex_rows")
        extras=[set(),set()];missing=[0,0]
        for j,stage in enumerate((vs,fs or vs)):
            model=(0,4)[j]
            for _,_,v in stage:
                ix=v["m_BlobIndex"];idx=v["m_KeywordIndices"]
                need(type(ix) is int and 0<=ix<len(entries) and type(idx) is list and len(idx)==len(set(idx)) and all(type(i) is int and 0<=i<len(names) for i in idx) and not v.get("m_GlobalKeywordIndices") and not v.get("m_LocalKeywordIndices"),"row_identity")
                key=frozenset(names[i] for i in idx)
                if ix not in cache:cache[ix]=helper.decoded_modules(entries[ix][1],decoder,tmp)
                hashes=cache[ix][model]
                if not hashes:missing[j]+=1;continue
                if key not in keys:extras[j].add(key);continue
                by.setdefault((p,keys[key],model),set()).update(hashes)
        both=sum((p,i,0) in by and (p,i,4) in by for i in range(COUNTS[p]))
        observations.append(dict(pass_ordinal=p,both_stages=both,extra_vs=len(extras[0]),extra_fs=len(extras[1]),rows_without_execution_model=missing,native_keyword_routing=False))
    return observations,by


def verify(a):
    previous();s=json.loads(a.staged.read_text())
    need(s["status"]=="STAGED_P05_SIXTEENTH_NATIVE_ORIGINAL_NAME" and s["expected_routes"]==COUNTS and s["original_source_name_verified"] and s["name_only_control_same_source_bodies"],"stage_receipt")
    raw=(a.project/"GTNativeRequests.json").read_bytes();need(sha(raw)==s["request_sha256"],"request_sha")
    req=json.loads(raw);need(req["counts"]==COUNTS and req["modes"]==MODES and req["keys"]==[[[]]],"request_scope")
    u=json.loads((a.project/"ProbeResults/gt-native-editor.json").read_text())
    need(u["unityVersion"]=="2021.3.45f2" and u["androidVulkanOnly"] and u["requestSha256"]==s["request_sha256"] and len(u["arms"])==2 and not u["variantCollectionCreated"],"editor_receipt")
    paths=[a.project/("Assets/GTNative%d.shader"%i) for i in range(2)]
    native_name=exported_shader_identity(paths[0].read_text());need(bool(native_name) and native_name!=CONTROL and exported_shader_identity(paths[1].read_text())==CONTROL,"source_name")
    arms=[];maps=[]
    with tempfile.TemporaryDirectory(prefix="gt-sixteenth-native-decode-",dir=a.out.parent) as td:
        for i,r in enumerate(u["arms"]):
            need(r["arm"]==i and r["shaderSha256"]==s["shader_sha256"][i]==sha(paths[i].read_bytes()),"shader_sha")
            if not r["compiled"]:
                arms.append(dict(arm=i,compiled=False,errors=r["errors"],checkpoint=r["checkpoint"] if r["checkpoint"] in ("import","build","check") else "unknown"));maps.append({});continue
            data=(a.project/("ProbeResults/Private%d/gt-native%d"%(i,i))).read_bytes()
            need(0<len(data)<=256*1024*1024 and sha(data)==r["bundleSha256"] and r["errors"]==0,"bundle_sha")
            rows,by=inspect(data,i,req,a.decoder,Path(td),[native_name,CONTROL])
            arms.append(dict(arm=i,compiled=True,errors=0,passes=rows));maps.append(by)
    full=all(x["compiled"] and [p["both_stages"] for p in x["passes"]]==COUNTS and all(p["extra_vs"]==p["extra_fs"]==0 and p["rows_without_execution_model"]==[0,0] for p in x["passes"]) for x in arms)
    common=set(maps[0])&set(maps[1]);equal=sum(maps[0][k]==maps[1][k] for k in common)
    per=[dict(pass_ordinal=p,common=sum(k[0]==p for k in common),equal=sum(k[0]==p and maps[0][k]==maps[1][k] for k in common)) for p in range(1)]
    return dict(status="OBSERVED_P05_SIXTEENTH_NATIVE_ORIGINAL_NAME",source_stage=s,unity_version=u["unityVersion"],android_vulkan_only=True,arms=arms,both_full_exact=full,common_route_stage_entries=len(common),equal_debug_stripped_module_sets=equal,different_debug_stripped_module_sets=len(common)-equal,per_pass_module_parity=per,single_untagged_pass_module_parity=bool(full and len(common)==equal==2),original_name_compile_verified=bool(arms[0]["compiled"] and full),original_runtime_keyword_mapping_verified=False,original_stage_sharing_verified=False,original_materials_staged=False,same_export_guid_verified=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    named.selftest();previous()
    x=single_block("fixture_body",[[]])
    need(x.count("fixture_body")==1 and "#pragma multi_compile" not in x and "#pragma shader_feature" not in x,"single_empty_route")
    for bad in ([],[["UNKNOWN"]],[[],[]]):
        try:single_block("fixture_body",bad)
        except ValueError:pass
        else:raise AssertionError("invalid keyword route admitted")
    print("GT_P05_SIXTEENTH_NATIVE_ORIGINAL_NAME_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.project.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-sixteenth-native-original-name-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_SIXTEENTH_NATIVE_ORIGINAL_NAME_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"named_receipt","named_scope","translation_replay","route_replay","source_replay","single_empty_route","name_only","classified_stage_block","source_name","single_empty_route","name_only","exact_keyword_pair","exact_population","projected_population","fixed_bit_scope","nonbijective_projection","public_native_scope","wrapper","project","stage_receipt","request_sha","request_scope","editor_receipt","shader_sha","bundle_sha","paths"}
        code=str(e)
        classified={"translation_replay","route_replay","table","source_topology","named_population","stage_rows","exact_rows","projection_identity","projection_population","range_contract","layout_states","source_name","single_empty_route","name_only","exact_keyword_pair","exact_population","projected_population","shadow_population","fixed_bit_scope","nonbijective_projection","public_native_scope","public_projection","wrapper","layout","route_population","route_guard","original_921_property_count_drift","unclassified"}
        safe=code in allowed or (code.startswith("classified_stage_block:") and code.split(":",1)[1] in classified)
        print("GT_P05_SIXTEENTH_NATIVE_ORIGINAL_NAME_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(code if safe else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
