#!/usr/bin/env python3
"""Rank-22 original-name native keyword routing versus neutral explicit
control, same privately reconstructed stage bodies, isolated Android Vulkan.
No original runtime mapping, material admission, player or production install.
"""
import argparse,contextlib,json,re,shutil,tempfile
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_twenty_second_weighted_residual_translation_routes as rank22
from scripts import gt_p05_twenty_second_weighted_residual_named_pairs as named
from scripts import gt_p05_twentieth_native_property_contract_repair as prop_repair
from scripts import t3_particle108_source_propstate as prop
from collections import Counter
from scripts import gt_p05_second_weighted_residual_translation as second
from scripts import gt_p05_second_weighted_residual_unity_pairs as prior
from scripts.w1_recover_depth_passes import stage_variants
from scripts.w1_recover_graphics_programs import decoded_platforms,records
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

need=rank22.need
sha=prior.sha
EXACT=[8,13,8,2]
COUNTS=[16,13,8,2]
MODES=["ForwardBase","ForwardAdd","Deferred","ShadowCaster"]
EDITOR=Path("android-port/Experiments/GT/Editor/P05SecondUnityPairsProbe.cs")
CONTROL="Hidden/GT/P05TwentySecondExplicitControl"
PROOF=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-twenty-second-weighted-residual-named-pairs-actual-49249823427.json")

def previous():
    translation=named.prior()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49249823427 and r["head"]=="af05e8abcd74e61f81724fd51db3ba07689af821" and r["conclusion"]=="success" and r["actual_observed"] and r["independent_aggregate_pass"] and r["cleanup_pass"] and r["artifact_api_and_upload_log_digest_agree"],"named_receipt")
    need(q["rank"]==22 and q["source_candidate"]==translation["source_candidate"] and q["exact_rank22_translation_route_replay"] and q["all_candidate_pairs_compiled"] and q["source_exact_pairs_by_pass"]==EXACT and q["source_orphan_vertices_by_pass"]==[8,0,0,0] and q["source_pass_modes"]==MODES and q["keyword_universe_sizes"]==[5,9,3,3] and q["summary"]["exact"]["compiled_pairs"]==31 and q["summary"]["projected"]["compiled_pairs"]==8 and q["common_removed_keyword"] and q["distinct_projected_fragment_routes"]==q["distinct_projected_fragment_programs"]==8,"named_scope")
    return translation,q

def shadow_masks(keys,flags):
    sets=[set(k) for k in keys]
    need(len(sets)==2 and len({frozenset(k) for k in sets})==2,"shadow_population")
    universe=set.union(*sets);common=set.intersection(*sets);unknown=universe-public.PUBLIC
    need(len(universe)==3 and universe<=set(flags),"shadow_population")
    projected=[sorted(k-unknown) for k in sets]
    if unknown:
        need(len(unknown)==1 and unknown<=common and universe-unknown=={"SHADOWS_DEPTH","SHADOWS_CUBE"},"fixed_bit_scope")
        need({frozenset(k) for k in projected}=={frozenset(["SHADOWS_DEPTH"]),frozenset(["SHADOWS_CUBE"])} and all(set(k)|unknown==v for k,v in zip(projected,sets,strict=True)),"nonbijective_projection")
    else:
        need(universe<=public.PUBLIC,"public_native_scope")
    proof=dict(original_keyword_count=len(universe),unknown_keyword_count=len(unknown),unknown_always_enabled_count=len(unknown&common),unknown_route_populations=sorted(sum(k in v for v in sets) for k in unknown),unknown_serialized_flags=sorted(flags[k] for k in unknown),projection_bijective=len({tuple(k) for k in projected})==2,projected_keyword_count=len(universe-unknown),fixed_shadow_bit_count=len(unknown))
    need(proof["projection_bijective"],"nonbijective_projection")
    return projected,proof

def native_block(p,bodies,keys):
    need(0<=p<4 and len(bodies)==len(keys)==COUNTS[p] and len({tuple(k) for k in keys})==len(keys),"route_population")
    universe=set().union(*(set(k) for k in keys))
    need(universe<=public.PUBLIC and (len(universe)==[5,9,3][p] if p<3 else len(universe) in (2,3)),"public_native_scope")
    fwdadd="multi_compile_fwdadd_fullshadows" if p==1 and any(k.startswith("SHADOWS_") for k in universe) else "multi_compile_fwdadd"
    pragmas=["multi_compile_fwdbase",fwdadd,"multi_compile_prepassfinal","multi_compile_shadowcaster"]
    with patch.object(helper,"PRAGMAS",pragmas):
        body=helper.block(p,[dict(keywords=k,body=b) for k,b in zip(keys,bodies,strict=True)],True)
    need(body.count("#pragma "+pragmas[p]+"\n")==1 and body.count("#error Unmapped_original_keyword_set")==1,"route_guard")
    excluded=sorted(public.PUBLIC-universe)
    if excluded:body=body.replace("#pragma use_dxc vulkan\n","#pragma use_dxc vulkan\n#pragma skip_variants "+" ".join(excluded)+"\n",1)
    return body

def source_layout(parsed,passes,**kwargs):
    # Preserve the strict source serializer as default. Reuse only the
    # established bounded property opt-in after the actual typed error.
    try:
        text,meta=kr.shaderlab_layout(parsed,passes,**kwargs)
    except prop.PrivateContractError as e:
        need(e.category=="PROPERTY_FLAGS_OR_ATTRIBUTES","property_failure_"+e.category)
        obs=[];fragments=[]
        text,meta=prop_repair.property_layout(parsed,passes,obs,fragments,kr.shaderlab_layout,**kwargs)
        need(len(obs)==len(fragments)==1,"property_population")
        proof=dict(obs[0],strict_original_contract=False)
        fragment=fragments[0]
    else:
        fragment,_=prop.serialize_properties(parsed,allow_hidden_and_toggle=True,allow_out_of_range_defaults=kwargs.get("allow_out_of_range_defaults",False))
        ps=parsed["m_PropInfo"]["m_Props"]
        proof=dict(strict_original_contract=True,strict_failure_category=None,source_property_count=len(ps),flag_population={str(k):v for k,v in sorted(Counter(x["m_Flags"] for x in ps).items())},attribute_property_count=sum(bool(x["m_Attributes"]) for x in ps),exact_original_drawer_opt_in=False,texture_hdr_flag_opt_in=False,property_fragment_identity=True,property_fragment_sha256=sha(fragment.encode()))
    need(text.count(fragment)==1 and sha(fragment.encode())==proof["property_fragment_sha256"],"property_fragment_identity")
    return text,meta,proof,fragment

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
    flags=parsed["m_KeywordFlags"]
    need(len(names)==len(flags)==len(set(names)) and all(type(v) is int and 0<=v<=255 for v in flags),"keyword_flags")
    keys[3],shadow=shadow_masks(keys[3],dict(zip(names,flags,strict=True)))
    parts=layout.split("// Original stage programs attach here")
    need(len(parts)==5 and [len(r) for r in bodies]==COUNTS,"layout")
    native=parts[0];control=parts[0]
    for p,rows in enumerate(bodies):
        native+=native_block(p,rows,keys[p])+parts[p+1]
        control+=helper.block(p,[dict(keywords=prior.selector(p,i),body=v) for i,v in enumerate(rows)],False)+parts[p+1]
    for m in MODES:
        native=native.replace('"LIGHTMODE" = "'+m.upper()+'"','"LightMode" = "'+m+'"')
        control=control.replace('"LIGHTMODE" = "'+m.upper()+'"','"LightMode" = "'+m+'"')
    control,n=re.subn(r'(?m)^Shader "[^"\n]+" \{[ \t]*$',lambda _: 'Shader "'+CONTROL+'" {',control)
    need(n==1 and exported_shader_identity(native)==name and exported_shader_identity(control)==CONTROL and all(s.count("#error Unmapped_original_keyword_set")==4 and len(s.encode())<=64*1024*1024 for s in (native,control)),"wrapper")
    sl.verify_entrypoints(native,private,routes=keys)
    sl.verify_entrypoints(control,private,routes=[[prior.selector(p,i) for i in range(c)] for p,c in enumerate(COUNTS)])
    return [native.encode(),control.encode()],keys,shadow

def stage(a):
    translation,admitted=previous();saved=[];original=rank22.audit_tree
    def capture(tree,translated):
        need(all(translation[k]==v for k,v in translated.items()),"translation_replay")
        routes=original(tree,translated);need(routes==translation["route_audit"],"route_replay")
        private=a.work/"private-translation"
        pc=second.pc;parsed=tree["m_ParsedForm"]
        tables=[pc.records(s) for platform,s in pc.decoded_platforms(tree) if platform==4]
        need(len(tables)==1,"table")
        table=tables[0]
        exact,orphans,passes,distinct=av.enumerate_all(parsed,table,variants=pc.stage_variants,permutation=variant_key,linker=pc.linked_program,topology=(4,31,8,54))
        need([p["matched_pairs"] for p in passes]==EXACT and [p["unmatched_vertex"] for p in passes]==[8,0,0,0] and all(p["unmatched_fragment"]==0 for p in passes) and [mode_of(p["original_state"]) for p in passes]==MODES,"source_topology")
        folders={key:path.name for key,path in named.directory_map(tree,private,distinct).items()}
        counts=av.stage_parameter_records(exact,orphans,passes,table,private,folders)
        need(counts["original_variant_stages_with_parameter_records"]==70 and counts["resource_rebound_stages_verified_spirv_identical_excluding_debug"]==70 and counts["named_constant_buffer_candidate_stages_vulkan11_valid"]==70 and counts["distinct_original_parameter_blobs"]==38,"named_population")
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
        layout,details,property_proof,fragment=source_layout(parsed,passes,expected_property_count=len(props),allow_out_of_range_defaults=ranges["source_original_Range_default_outside_lower_upper_count"]>0)
        need(details["original_render_states_serialized"]==4,"layout_states")
        shaders,keys,shadow=wrappers(layout,parsed,exact,orphans,extended,private)
        need(all(s.decode().count(fragment)==1 for s in shaders),"property_arm_identity")
        masks=[dict(pass_ordinal=p,route_count=len(rs),keyword_count=len(set().union(*(set(k) for k in rs))),public_keyword_count=len(set().union(*(set(k) for k in rs))&public.PUBLIC),shadow_keyword_count=sum(k.startswith("SHADOWS_") for k in set().union(*(set(k) for k in rs)))) for p,rs in enumerate(keys)]
        saved.append((shaders,keys,len(props),counts["named_constant_buffer_reflected_offsets_verified"],property_proof,masks,shadow))
        return routes
    captured_errors=[]
    def classified_capture(tree,translated):
        try:return capture(tree,translated)
        except Exception as e:
            # rank22.actual classifies and catches some exceptions. Preserve a
            # bounded, anonymous code before that outer catch can hide it.
            known={"translation_replay","route_replay","table","source_topology","named_population","stage_rows","exact_rows","projection_identity","projection_population","range_contract","layout_states","property_population","property_fragment_identity","property_arm_identity","source_name","exact_keyword_pair","exact_population","projected_population","shadow_population","keyword_flags","fixed_bit_scope","nonbijective_projection","public_native_scope","public_projection","wrapper","layout","route_population","route_guard","original_921_property_count_drift"}
            captured_errors.append((type(e).__name__,str(e) if str(e) in known or str(e) in {"property_failure_"+x for x in prop.CATEGORIES} else "unclassified"))
            raise
    with patch.object(rank22,"audit_tree",side_effect=classified_capture):
        q=rank22.actual(a)
    if captured_errors:
        kind,code=captured_errors[0]
        print("GT_P05_TWENTY_SECOND_NATIVE_STAGE_CLASSIFIED type="+kind+" code="+code)
        raise ValueError("classified_stage_block:"+code)
    need(q==translation and len(saved)==1,"source_replay")
    shaders,keys,props,offsets,property_proof,masks,shadow=saved[0]
    need(not a.project.exists() and not a.project.is_symlink() and a.project.parent.is_dir(),"project")
    for d in ("Assets/Editor","Packages","ProjectSettings"):(a.project/d).mkdir(parents=True,exist_ok=False)
    for i,s in enumerate(shaders):(a.project/("Assets/GTNative%d.shader"%i)).write_bytes(s)
    request=json.dumps(dict(counts=COUNTS,modes=MODES,keys=keys),sort_keys=True,separators=(",",":")).encode()
    (a.project/"GTNativeRequests.json").write_bytes(request)
    shutil.copyfile(EDITOR,a.project/"Assets/Editor/P05SecondUnityPairsProbe.cs")
    (a.project/"Packages/manifest.json").write_text('{"dependencies":{}}\n')
    (a.project/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    return dict(status="STAGED_P05_TWENTY_SECOND_NATIVE_ORIGINAL_NAME",prior_named_pairs_run=49249823427,exact_source_translation_route_replay=True,original_source_name_verified=True,explicit_control_same_source_bodies=True,expected_routes=COUNTS,source_exact_pairs=31,source_projected_pairs=8,source_stage_slots=70,source_unique_programs=54,source_properties=props,named_reflected_offsets=offsets,native_pass_count=4,host_entrypoints=78,source_deferred_present=True,source_shadowcaster_present=True,shadow_projection=shadow,forwardadd_fullshadows=masks[1]["shadow_keyword_count"]>0,property_contract=property_proof,public_mask_observations=masks,shader_sha256=[sha(s) for s in shaders],request_sha256=sha(request),production=False,game=False,device=False,XAPK=False)

def inspect(blob,arm,req,decoder,tmp,shader_names):
    import UnityPy
    ts=[o.read_typetree() for o in UnityPy.load(blob).objects if o.type.name=="Shader"]
    ts=[t for t in ts if t["m_ParsedForm"]["m_Name"]==shader_names[arm]]
    need(len(ts)==1 and list(ts[0]["platforms"])==[18],"shader_platform")
    t=ts[0];parsed=t["m_ParsedForm"];names=parsed["m_KeywordNames"]
    need(len(names)==len(set(names)) and len(names)<=256,"keyword_table")
    subs=parsed["m_SubShaders"];need(len(subs)==1 and len(subs[0]["m_Passes"])==4,"pass_count")
    [(plat,segments)]=list(decoded_platforms(t));need(plat==18,"platform")
    entries=records(segments);cache={};observations=[];by={}
    for p,item in enumerate(subs[0]["m_Passes"]):
        need(mode_of(item["m_State"])==MODES[p] and item["m_Type"]==0,"pass_state")
        keys={frozenset(k):i for i,k in enumerate(req["keys"][p] if arm==0 else [prior.selector(p,i) for i in range(COUNTS[p])])}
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
        observations.append(dict(pass_ordinal=p,both_stages=both,extra_vs=len(extras[0]),extra_fs=len(extras[1]),rows_without_execution_model=missing,native_keyword_routing=arm==0))
    return observations,by

def verify(a):
    previous();s=json.loads(a.staged.read_text())
    need(s["status"]=="STAGED_P05_TWENTY_SECOND_NATIVE_ORIGINAL_NAME" and s["expected_routes"]==COUNTS and s["original_source_name_verified"] and s["explicit_control_same_source_bodies"],"stage_receipt")
    raw=(a.project/"GTNativeRequests.json").read_bytes();need(sha(raw)==s["request_sha256"],"request_sha")
    req=json.loads(raw);need(req["counts"]==COUNTS and req["modes"]==MODES and [len(k) for k in req["keys"]]==COUNTS,"request_scope")
    u=json.loads((a.project/"ProbeResults/gt-native-editor.json").read_text())
    need(u["unityVersion"]=="2021.3.45f2" and u["androidVulkanOnly"] and u["requestSha256"]==s["request_sha256"] and len(u["arms"])==2 and not u["variantCollectionCreated"],"editor_receipt")
    paths=[a.project/("Assets/GTNative%d.shader"%i) for i in range(2)]
    native_name=exported_shader_identity(paths[0].read_text());need(bool(native_name) and native_name!=CONTROL and exported_shader_identity(paths[1].read_text())==CONTROL,"source_name")
    arms=[];maps=[]
    with tempfile.TemporaryDirectory(prefix="gt-twenty-second-native-decode-",dir=a.out.parent) as td:
        for i,r in enumerate(u["arms"]):
            need(r["arm"]==i and r["shaderSha256"]==s["shader_sha256"][i]==sha(paths[i].read_bytes()),"shader_sha")
            if not r["compiled"]:
                arms.append(dict(arm=i,compiled=False,errors=r["errors"],checkpoint=r["checkpoint"] if r["checkpoint"] in ("import","build","check") else "unknown"));maps.append({});continue
            data=(a.project/("ProbeResults/Private%d/gt-native%d"%(i,i))).read_bytes()
            need(0<len(data)<=256*1024*1024 and sha(data)==r["bundleSha256"] and r["errors"]==0,"bundle_sha")
            rows,by=inspect(data,i,req,a.decoder,Path(td),[native_name,CONTROL])
            for p in rows:p["native_keyword_routing"]=i==0
            arms.append(dict(arm=i,compiled=True,errors=0,passes=rows));maps.append(by)
    full=all(x["compiled"] and [p["both_stages"] for p in x["passes"]]==COUNTS and all(p["extra_vs"]==p["extra_fs"]==0 and p["rows_without_execution_model"]==[0,0] for p in x["passes"]) for x in arms)
    common=set(maps[0])&set(maps[1]);equal=sum(maps[0][k]==maps[1][k] for k in common)
    per=[dict(pass_ordinal=p,common=sum(k[0]==p for k in common),equal=sum(k[0]==p and maps[0][k]==maps[1][k] for k in common)) for p in range(4)]
    return dict(status="OBSERVED_P05_TWENTY_SECOND_NATIVE_ORIGINAL_NAME",source_stage=s,unity_version=u["unityVersion"],android_vulkan_only=True,arms=arms,both_full_exact=full,common_route_stage_entries=len(common),equal_debug_stripped_module_sets=equal,different_debug_stripped_module_sets=len(common)-equal,per_pass_module_parity=per,all_four_native_passes_module_parity=bool(full and len(common)==equal==78),original_name_compile_verified=bool(arms[0]["compiled"] and full),original_runtime_keyword_mapping_verified=False,original_stage_sharing_verified=False,original_materials_staged=False,same_export_guid_verified=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    named.selftest();previous()
    flags={"PRIVATE_FIXTURE":0,"SHADOWS_DEPTH":0,"SHADOWS_CUBE":0}
    keys,proof=shadow_masks([["PRIVATE_FIXTURE","SHADOWS_DEPTH"],["PRIVATE_FIXTURE","SHADOWS_CUBE"]],flags)
    need(keys==[["SHADOWS_DEPTH"],["SHADOWS_CUBE"]] and proof["fixed_shadow_bit_count"]==1 and proof["projection_bijective"],"fixed_fixture")
    direct=[["SHADOWS_CUBE"],["SHADOWS_DEPTH","INSTANCING_ON"]]
    need(shadow_masks(direct,{k:0 for row in direct for k in row})[1]["fixed_shadow_bit_count"]==0,"direct_fixture")
    for bad in ([["PRIVATE_FIXTURE","SHADOWS_DEPTH"],["SHADOWS_CUBE"]],[["PRIVATE_FIXTURE","SHADOWS_DEPTH","SHADOWS_CUBE"],["PRIVATE_FIXTURE","SHADOWS_DEPTH"]]):
        try:shadow_masks(bad,flags)
        except ValueError:pass
        else:raise AssertionError("invalid fixed projection admitted")
    fixtures=[["DIRECTIONAL","INSTANCING_ON","LIGHTPROBE_SH","SHADOWS_SCREEN","VERTEXLIGHT_ON"],["DIRECTIONAL","POINT","SPOT","POINT_COOKIE","DIRECTIONAL_COOKIE","SHADOWS_DEPTH","SHADOWS_CUBE","SHADOWS_SOFT","SHADOWS_SCREEN"],["INSTANCING_ON","UNITY_HDR_ON","LIGHTPROBE_SH"]]
    populations=[list(range(1,16))+[31],[1,2,4,8,16,32,64,128,256,3,5,9,17],list(range(8))]
    for p,(names,ms) in enumerate(zip(fixtures,populations,strict=True)):
        masks=[sorted(k for i,k in enumerate(names) if m&(1<<i)) for m in ms]
        body=native_block(p,["fixture_%d"%i for i in range(COUNTS[p])],masks)
        need(body.count("#error Unmapped_original_keyword_set")==1 and "#pragma skip_variants " in body,"guard_control")
        need("#pragma "+["multi_compile_fwdbase","multi_compile_fwdadd_fullshadows","multi_compile_prepassfinal"][p]+"\n" in body,"guard_control")
    need("#pragma multi_compile_shadowcaster\n" in native_block(3,["fixture_a","fixture_b"],keys),"shadow_fixture")
    for bad in ([keys[0],keys[0]],[keys[0],["PRIVATE_FIXTURE"]]):
        try:native_block(3,["fixture"]*2,bad)
        except ValueError:pass
        else:raise AssertionError("invalid source masks admitted")
    need(len(MODES)==len(EXACT)==len(COUNTS)==4 and sum(COUNTS)==39 and EDITOR.is_file(),"guard_control")
    print("GT_P05_TWENTY_SECOND_NATIVE_ORIGINAL_NAME_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.project.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-twenty-second-native-original-name-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TWENTY_SECOND_NATIVE_ORIGINAL_NAME_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"named_receipt","named_scope","translation_replay","route_replay","source_replay","classified_stage_block","source_name","exact_keyword_pair","exact_population","projected_population","fixed_bit_scope","nonbijective_projection","public_native_scope","wrapper","project","stage_receipt","request_sha","request_scope","editor_receipt","shader_sha","bundle_sha","paths","strip_prior","strip_scope","filter_identity","filter_scope","filter_events","filter_partition"}
        code=str(e)
        classified={"translation_replay","route_replay","table","source_topology","named_population","stage_rows","exact_rows","projection_identity","projection_population","range_contract","layout_states","property_population","property_fragment_identity","property_arm_identity","source_name","exact_keyword_pair","exact_population","projected_population","shadow_population","keyword_flags","fixed_bit_scope","nonbijective_projection","public_native_scope","public_projection","wrapper","layout","route_population","route_guard","original_921_property_count_drift","unclassified"}
        safe=code in allowed or (code.startswith("classified_stage_block:") and code.split(":",1)[1] in classified|{"property_failure_"+x for x in prop.CATEGORIES})
        print("GT_P05_TWENTY_SECOND_NATIVE_ORIGINAL_NAME_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(code if safe else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
