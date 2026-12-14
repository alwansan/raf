#!/usr/bin/env python3
"""Rank-fourteen original-name native keyword routing versus neutral explicit
control, same privately reconstructed stage bodies, isolated Android Vulkan.
No original runtime mapping, material admission, player or production install.
"""
import argparse,contextlib,json,re,shutil,tempfile
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_fourteenth_weighted_residual_translation_routes as fourteenth
from scripts import gt_p05_fourteenth_weighted_residual_named_pairs as named
from scripts import gt_p05_second_weighted_residual_translation as second
from scripts import gt_p05_second_weighted_residual_unity_pairs as prior
from scripts import gt_p05_second_weighted_residual_hybrid_routes as hybrid
from scripts import gt_p05_second_weighted_residual_fixed_shadow as fixed
from scripts import gt_p05_top_weighted_residual_native_routes as helper
from scripts import gt_p05_top_weighted_residual_engine_pragma as public
from scripts import gt_original_921_all_variants as av
from scripts import gt_original_921_keyword_routes as kr
from scripts import gt_original_921_shaderlab as sl
from scripts.gt_translate_next_remaining_23_shader48 import original_range_contract_safe_census
from scripts.w1_recover_depth_passes import variant_key
from scripts.gt_keyword_candidate_plan import mode_of
from scripts.restore_builtin_shaders import exported_shader_identity
from tools.gt_top_engine_orphan_routes.audit import keywords

need=fourteenth.need
sha=prior.sha
EXACT=[8,13,8,2]
COUNTS=[16,13,8,2]
MODES=prior.MODES
CONTROL="Hidden/GT/P05FourteenthExplicitControl"
PROOF=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-fourteenth-weighted-residual-named-pairs-actual-49184470806.json")

def previous():
    translation=named.prior()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49184470806 and r["head"]=="40c7f6a4d3aab608a02347825b1b7bfea6652e82" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"],"named_receipt")
    need(q["rank"]==14 and q["source_candidate"]==translation["source_candidate"] and q["exact_rank14_translation_route_replay"] and q["all_candidate_pairs_compiled"] and q["source_exact_pairs_by_pass"]==EXACT and q["source_pass_modes"]==MODES and q["summary"]["exact"]["compiled_pairs"]==31 and q["summary"]["projected"]["compiled_pairs"]==8 and q["common_removed_keyword"] and q["distinct_projected_fragment_routes"]==q["distinct_projected_fragment_programs"]==8,"named_scope")
    return translation,q

def shadow_masks(keys):
    masks=[frozenset(k) for k in keys]
    need(len(masks)==2 and len(set(masks))==2 and all(len(k)==len(x) for k,x in zip(masks,keys,strict=True)),"shadow_population")
    universe=set().union(*masks);outside=universe-public.PUBLIC
    # The source may contain one engine-fixed bit. Only admit the documented
    # ShadowCaster fixed keyword when present in both authenticated routes.
    need(not outside or outside=={"UNITY_PASS_SHADOWCASTER"} and all(outside<=k for k in masks),"fixed_bit_scope")
    projected=[sorted(k-outside) for k in masks]
    need(len({tuple(k) for k in projected})==2 and all(set(k)<=public.PUBLIC and set(k)|outside==set(m) for k,m in zip(projected,masks,strict=True)),"nonbijective_projection")
    return projected,len(outside)

def shadow_block(bodies,keys):
    need(len(bodies)==len(keys)==2 and len({tuple(k) for k in keys})==2,"shadow_population")
    universe=sorted(set().union(*(set(k) for k in keys)))
    need(set(universe)<={"SHADOWS_DEPTH","SHADOWS_CUBE","INSTANCING_ON"} and bool({"SHADOWS_DEPTH","SHADOWS_CUBE"}&set(universe)),"public_projection")
    body=kr.routed_stage([dict(enabled=k,program=i) for i,k in enumerate(keys)],universe,{i:b for i,b in enumerate(bodies)})
    need(body.count("#error Unmapped_original_keyword_set")==1,"route_guard")
    # Only remove public bits absent from every authenticated source key.
    # Do not guess a two-of-four mask filter. Unsupported native variants
    # remain fail-closed and will be classified by the isolated Unity probe.
    pragmas=["#pragma multi_compile_shadowcaster"]
    if "INSTANCING_ON" in universe:pragmas.append("#pragma multi_compile_instancing")
    excluded=sorted({"SHADOWS_DEPTH","SHADOWS_CUBE"}-set(universe))
    if excluded:pragmas.append("#pragma skip_variants "+" ".join(excluded))
    return "\n".join(["HLSLPROGRAM","#pragma target 5.0","#pragma vertex gt_vs_main","#pragma fragment gt_fs_main","#pragma use_dxc vulkan",*pragmas,body,"ENDHLSL"])

def wrappers(layout,parsed,exact,orphans,bodies,private):
    name=parsed["m_Name"]
    need(type(name) is str and bool(name) and name!=CONTROL and exported_shader_identity(layout)==name and re.fullmatch(r'[^"\\\x00-\x1f\x7f]+',name) is not None,"source_name")
    names=parsed["m_KeywordNames"];keys=[[] for _ in MODES]
    for pair in exact:
        v=keywords(pair["vs"],names);f=keywords(pair["fs"],names)
        need(v==f,"exact_keyword_pair");keys[pair["pass"]].append(sorted(v))
    need([len(x) for x in keys]==EXACT,"exact_population")
    for o in orphans:
        need(o["pass"]==0,"projected_pass");keys[0].append(sorted(keywords(o["variant"],names)))
    need([len(x) for x in keys]==COUNTS and all(len({tuple(k) for k in x})==len(x) for x in keys),"projected_population")
    keys[3],fixed_bits=shadow_masks(keys[3])
    parts=layout.split("// Original stage programs attach here")
    need(len(parts)==5 and [len(r) for r in bodies]==COUNTS,"layout")
    native=parts[0];control=parts[0]
    for p,rows in enumerate(bodies):
        native+=(hybrid.block(p,rows,keys[p]) if p<3 else shadow_block(rows,keys[p]))+parts[p+1]
        control+=helper.block(p,[dict(keywords=prior.selector(p,i),body=v) for i,v in enumerate(rows)],False)+parts[p+1]
    for m in MODES:
        native=native.replace('"LIGHTMODE" = "'+m.upper()+'"','"LightMode" = "'+m+'"')
        control=control.replace('"LIGHTMODE" = "'+m.upper()+'"','"LightMode" = "'+m+'"')
    control,n=re.subn(r'(?m)^Shader "[^"\n]+" \{[ \t]*$',lambda _: 'Shader "'+CONTROL+'" {',control)
    need(n==1 and exported_shader_identity(native)==name and exported_shader_identity(control)==CONTROL and all(s.count("#error Unmapped_original_keyword_set")==4 and len(s.encode())<=64*1024*1024 for s in (native,control)),"wrapper")
    sl.verify_entrypoints(native,private,routes=keys)
    sl.verify_entrypoints(control,private,routes=[[prior.selector(p,i) for i in range(c)] for p,c in enumerate(COUNTS)])
    return [native.encode(),control.encode()],keys,fixed_bits

def stage(a):
    translation,admitted=previous();saved=[];original=fourteenth.audit_tree
    def capture(tree,translated):
        need(all(translation[k]==v for k,v in translated.items()),"translation_replay")
        routes=original(tree,translated);need(routes==translation["route_audit"],"route_replay")
        private=a.work/"private-translation"
        pc=second.pc;parsed=tree["m_ParsedForm"]
        tables=[pc.records(s) for platform,s in pc.decoded_platforms(tree) if platform==4]
        need(len(tables)==1,"table")
        table=tables[0]
        exact,orphans,passes,distinct=av.enumerate_all(parsed,table,variants=pc.stage_variants,permutation=variant_key,linker=pc.linked_program,topology=(4,31,8,55))
        need([p["matched_pairs"] for p in passes]==EXACT and [p["unmatched_vertex"] for p in passes]==[8,0,0,0] and [mode_of(p["original_state"]) for p in passes]==MODES,"source_topology")
        folders={key:path.name for key,path in named.directory_map(tree,private,distinct).items()}
        counts=av.stage_parameter_records(exact,orphans,passes,table,private,folders)
        need(counts["original_variant_stages_with_parameter_records"]==70 and counts["resource_rebound_stages_verified_spirv_identical_excluding_debug"]==70 and counts["named_constant_buffer_candidate_stages_vulkan11_valid"]==70 and counts["distinct_original_parameter_blobs"]==42,"named_population")
        stage_rows=json.loads((private/"original-private-parameter-records.json").read_text())["stage_records"]
        need(len(stage_rows)==70,"stage_rows")
        def converted(v):return dict(v,program_ref=folders[v["program_ref"]])
        rows=[[] for _ in MODES]
        for i,p in enumerate(exact):
            rows[p["pass"]].append(helper.route_body(private,stage_rows,converted(p["vs"]),converted(p["fs"]),2*i,2*i+1))
        need([len(r) for r in rows]==EXACT,"exact_rows")
        extended=[list(r) for r in rows];selected=[];removed=[]
        for i,o in enumerate(orphans):
            p,bit=named.choose(o,exact,parsed["m_KeywordNames"],distinct)
            js=[j for j,x in enumerate(exact) if x["fs"] is p["fs"] and x["pass"]==p["pass"] and x["subshader"]==p["subshader"]]
            need(len(js)==1 and p["pass"]==0,"projection_identity");j=js[0]
            selected.append(j);removed.append(bit)
            extended[0].append(helper.route_body(private,stage_rows,converted(p["vs"]),converted(p["fs"]),62+i,2*j+1))
        need(len(set(selected))==8 and len(set(removed))==1 and [len(r) for r in extended]==COUNTS and all(extended[i][:len(r)]==r for i,r in enumerate(rows)),"projection_population")
        props=parsed["m_PropInfo"]["m_Props"];ranges=original_range_contract_safe_census(parsed)
        need(ranges["source_original_Range_nonzero_unused_fourth_lane_count"]==ranges["source_original_Range_inverted_lower_upper_count"]==0,"range_contract")
        layout,details=kr.shaderlab_layout(parsed,passes,expected_property_count=len(props),allow_out_of_range_defaults=ranges["source_original_Range_default_outside_lower_upper_count"]>0)
        need(details["original_render_states_serialized"]==4,"layout_states")
        shaders,keys,fixed_bits=wrappers(layout,parsed,exact,orphans,extended,private)
        saved.append((shaders,keys,len(props),counts["named_constant_buffer_reflected_offsets_verified"],fixed_bits))
        return routes
    captured_errors=[]
    def classified_capture(tree,translated):
        try:return capture(tree,translated)
        except Exception as e:
            # fourteenth.actual classifies and catches some exceptions. Preserve a
            # bounded, anonymous code before that outer catch can hide it.
            known={"translation_replay","route_replay","table","source_topology","named_population","stage_rows","exact_rows","projection_identity","projection_population","range_contract","layout_states","source_name","exact_keyword_pair","exact_population","projected_population","shadow_population","fixed_bit_scope","nonbijective_projection","public_native_scope","public_projection","wrapper","layout","route_population","route_guard","original_921_property_count_drift"}
            captured_errors.append((type(e).__name__,str(e) if str(e) in known else "unclassified"))
            raise
    with patch.object(fourteenth,"audit_tree",side_effect=classified_capture):
        q=fourteenth.actual(a)
    if captured_errors:
        kind,code=captured_errors[0]
        print("GT_P05_FOURTEENTH_NATIVE_STAGE_CLASSIFIED type="+kind+" code="+code)
        raise ValueError("classified_stage_block:"+code)
    need(q==translation and len(saved)==1,"source_replay")
    shaders,keys,props,offsets,fixed_bits=saved[0]
    need(not a.project.exists() and not a.project.is_symlink() and a.project.parent.is_dir(),"project")
    for d in ("Assets/Editor","Packages","ProjectSettings"):(a.project/d).mkdir(parents=True,exist_ok=False)
    for i,s in enumerate(shaders):(a.project/("Assets/GTNative%d.shader"%i)).write_bytes(s)
    request=json.dumps(dict(counts=COUNTS,modes=MODES,keys=keys),sort_keys=True,separators=(",",":")).encode()
    (a.project/"GTNativeRequests.json").write_bytes(request)
    shutil.copyfile(prior.EDITOR,a.project/"Assets/Editor/P05SecondUnityPairsProbe.cs")
    (a.project/"Packages/manifest.json").write_text('{"dependencies":{}}\n')
    (a.project/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    return dict(status="STAGED_P05_FOURTEENTH_NATIVE_ORIGINAL_NAME",prior_named_pairs_run=49184470806,exact_source_translation_route_replay=True,original_source_name_verified=True,explicit_control_same_source_bodies=True,expected_routes=COUNTS,source_exact_pairs=31,source_projected_pairs=8,source_stage_slots=70,source_unique_programs=55,source_properties=props,named_reflected_offsets=offsets,native_pass_count=4,host_entrypoints=78,source_shadow_fixed_bit_count=fixed_bits,shadow_projection_bijective=True,source_bit_present_in_both_shadow_routes=fixed_bits==1,source_shadow_public_masks_direct=fixed_bits==0,shader_sha256=[sha(s) for s in shaders],request_sha256=sha(request),production=False,game=False,device=False,XAPK=False)

def verify(a):
    previous();s=json.loads(a.staged.read_text())
    need(s["status"]=="STAGED_P05_FOURTEENTH_NATIVE_ORIGINAL_NAME" and s["expected_routes"]==COUNTS and s["original_source_name_verified"] and s["explicit_control_same_source_bodies"],"stage_receipt")
    raw=(a.project/"GTNativeRequests.json").read_bytes();need(sha(raw)==s["request_sha256"],"request_sha")
    req=json.loads(raw);need(req["counts"]==COUNTS and req["modes"]==MODES and [len(k) for k in req["keys"]]==COUNTS,"request_scope")
    u=json.loads((a.project/"ProbeResults/gt-native-editor.json").read_text())
    need(u["unityVersion"]=="2021.3.45f2" and u["androidVulkanOnly"] and u["requestSha256"]==s["request_sha256"] and len(u["arms"])==2 and not u["variantCollectionCreated"],"editor_receipt")
    paths=[a.project/("Assets/GTNative%d.shader"%i) for i in range(2)]
    native_name=exported_shader_identity(paths[0].read_text());need(bool(native_name) and native_name!=CONTROL and exported_shader_identity(paths[1].read_text())==CONTROL,"source_name")
    arms=[];maps=[]
    with tempfile.TemporaryDirectory(prefix="gt-fourteenth-native-decode-",dir=a.out.parent) as td:
        for i,r in enumerate(u["arms"]):
            need(r["arm"]==i and r["shaderSha256"]==s["shader_sha256"][i]==sha(paths[i].read_bytes()),"shader_sha")
            if not r["compiled"]:
                arms.append(dict(arm=i,compiled=False,errors=r["errors"],checkpoint=r["checkpoint"] if r["checkpoint"] in ("import","build","check") else "unknown"));maps.append({});continue
            data=(a.project/("ProbeResults/Private%d/gt-native%d"%(i,i))).read_bytes()
            need(0<len(data)<=256*1024*1024 and sha(data)==r["bundleSha256"] and r["errors"]==0,"bundle_sha")
            with patch.object(prior,"NAMES",[native_name,CONTROL]),patch.multiple(hybrid,COUNTS=COUNTS,MODES=MODES):
                rows,by=hybrid.inspect(data,i,req,a.decoder,Path(td))
            for p in rows:p["native_keyword_routing"]=i==0
            arms.append(dict(arm=i,compiled=True,errors=0,passes=rows));maps.append(by)
    full=all(x["compiled"] and [p["both_stages"] for p in x["passes"]]==COUNTS and all(p["extra_vs"]==p["extra_fs"]==0 and p["rows_without_execution_model"]==[0,0] for p in x["passes"]) for x in arms)
    common=set(maps[0])&set(maps[1]);equal=sum(maps[0][k]==maps[1][k] for k in common)
    per=[dict(pass_ordinal=p,common=sum(k[0]==p for k in common),equal=sum(k[0]==p and maps[0][k]==maps[1][k] for k in common)) for p in range(4)]
    return dict(status="OBSERVED_P05_FOURTEENTH_NATIVE_ORIGINAL_NAME",source_stage=s,unity_version=u["unityVersion"],android_vulkan_only=True,arms=arms,both_full_exact=full,common_route_stage_entries=len(common),equal_debug_stripped_module_sets=equal,different_debug_stripped_module_sets=len(common)-equal,per_pass_module_parity=per,all_four_native_passes_module_parity=bool(full and len(common)==equal==78),original_name_compile_verified=bool(arms[0]["compiled"] and full),original_shadow_serialized_keyword_identity_verified=False,original_runtime_keyword_mapping_verified=False,original_stage_sharing_verified=False,original_materials_staged=False,same_export_guid_verified=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    named.selftest();previous()
    direct=[["SHADOWS_DEPTH"],["SHADOWS_CUBE","INSTANCING_ON"]]
    need(shadow_masks(direct)==([sorted(k) for k in direct],0),"projection_control")
    fixed_keys=[sorted(k+["UNITY_PASS_SHADOWCASTER"]) for k in direct]
    need(shadow_masks(fixed_keys)==([sorted(k) for k in direct],1),"projection_control")
    for bad in ([["SHADOWS_DEPTH","UNKNOWN"],["SHADOWS_CUBE","UNKNOWN"]],[["SHADOWS_DEPTH","UNITY_PASS_SHADOWCASTER"],["SHADOWS_CUBE"]],[["SHADOWS_DEPTH"],["SHADOWS_DEPTH"]]):
        try:shadow_masks(bad)
        except ValueError:pass
        else:raise AssertionError("invalid projection admitted")
    out=shadow_block(["fixture_a","fixture_b"],[["SHADOWS_DEPTH"],["INSTANCING_ON","SHADOWS_DEPTH"]])
    need(out.count("#error Unmapped_original_keyword_set")==1 and "#pragma skip_variants SHADOWS_CUBE" in out and out.count("fixture_a")==out.count("fixture_b")==1,"projection_control")
    print("GT_P05_FOURTEENTH_NATIVE_ORIGINAL_NAME_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.project.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-fourteenth-native-original-name-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_FOURTEENTH_NATIVE_ORIGINAL_NAME_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"named_receipt","named_scope","translation_replay","route_replay","source_replay","classified_stage_block","source_name","exact_keyword_pair","exact_population","projected_population","fixed_bit_scope","nonbijective_projection","public_native_scope","wrapper","project","stage_receipt","request_sha","request_scope","editor_receipt","shader_sha","bundle_sha","paths"}
        code=str(e)
        classified={"translation_replay","route_replay","table","source_topology","named_population","stage_rows","exact_rows","projection_identity","projection_population","range_contract","layout_states","source_name","exact_keyword_pair","exact_population","projected_population","shadow_population","fixed_bit_scope","nonbijective_projection","public_native_scope","public_projection","wrapper","layout","route_population","route_guard","original_921_property_count_drift","unclassified"}
        safe=code in allowed or (code.startswith("classified_stage_block:") and code.split(":",1)[1] in classified)
        print("GT_P05_FOURTEENTH_NATIVE_ORIGINAL_NAME_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(code if safe else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
