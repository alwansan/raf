#!/usr/bin/env python3
"""Isolated Unity Vulkan exact-route versus exact+projected source-body control.
Diagnostic selectors only: no production keyword routing or original GUID claim.
"""
import argparse,contextlib,json,re,shutil,tempfile
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_second_weighted_residual_named_pairs as pairs
from scripts import gt_p05_second_weighted_residual_translation as second
from scripts import gt_p05_second_weighted_residual_route_audit as audit
from scripts import gt_p05_top_weighted_residual_native_routes as helper
from scripts import gt_original_921_all_variants as av
from scripts import gt_original_921_keyword_routes as kr
from scripts import gt_original_921_shaderlab as sl
from scripts.gt_translate_next_remaining_23_shader48 import original_range_contract_safe_census
from scripts.w1_recover_depth_passes import variant_key,stage_variants
from scripts.gt_keyword_candidate_plan import mode_of
from scripts.w1_recover_graphics_programs import decoded_platforms,records

need=second.need
sha=helper.old.sha
PROOF=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-second-weighted-residual-named-pairs-actual-49099509564.json")
EDITOR=Path("android-port/Experiments/GT/Editor/P05SecondUnityPairsProbe.cs")
COUNTS=[[8,13,8,4],[16,13,8,4]]
MODES=["ForwardBase","ForwardAdd","Deferred","ShadowCaster"]
NAMES=["Hidden/GT/P05SecondExact","Hidden/GT/P05SecondProjected"]
def previous():
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49099509564 and r["head"]=="780086a391703d3af7cf3966936ed3b21590403e" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"],"named_receipt")
    need(q["rank"]==2 and q["all_candidate_pairs_compiled"] and q["source_exact_pairs_by_pass"]==COUNTS[0] and q["source_pass_modes"]==MODES and q["summary"]["exact"]["compiled_pairs"]==33 and q["summary"]["projected"]["compiled_pairs"]==8 and q["common_removed_keyword"] and q["distinct_projected_fragment_routes"]==q["distinct_projected_fragment_programs"]==8 and not q["original_runtime_keyword_mapping_verified"],"named_scope")
    return q

def selector(p,i):return helper.selector(p,i)

def wrapper(layout,rows,arm,private):
    parts=layout.split("// Original stage programs attach here")
    need(len(parts)==5 and [len(r) for r in rows]==COUNTS[arm],"layout")
    text=parts[0]
    for p,rs in enumerate(rows):
        text+=helper.block(p,[dict(keywords=selector(p,i),body=body) for i,body in enumerate(rs)],False)+parts[p+1]
    for mode in MODES:text=text.replace('"LIGHTMODE" = "'+mode.upper()+'"','"LightMode" = "'+mode+'"')
    text,n=re.subn(r'(?m)^Shader "[^"\n]+" \{[ \t]*$',lambda _: 'Shader "'+NAMES[arm]+'" {',text)
    need(n==1 and text.count("#error Unmapped_original_keyword_set")==4 and len(text.encode())<=64*1024*1024,"wrapper")
    sl.verify_entrypoints(text,private,routes=[[selector(p,i) for i in range(n)] for p,n in enumerate(COUNTS[arm])])
    return text.encode()

def stage(a):
    prior=previous();saved=[]
    original=second.translate_tree
    def recover(tree,private):
        route=audit.audit_tree(tree,private)
        admitted=pairs.prior()
        need(all(admitted[k]==v for k,v in route.items()),"route_replay")
        trans=original(tree,private);t=audit.prior()
        need(all(t[k]==v for k,v in trans.items()),"translation_replay")
        pc=second.pc;parsed=tree["m_ParsedForm"]
        tables=[pc.records(s) for platform,s in pc.decoded_platforms(tree) if platform==4]
        need(len(tables)==1,"table")
        table=tables[0]
        exact,orphans,passes,distinct=av.enumerate_all(parsed,table,variants=pc.stage_variants,permutation=variant_key,linker=pc.linked_program,topology=(4,33,8,58))
        need([p["matched_pairs"] for p in passes]==COUNTS[0] and [p["unmatched_vertex"] for p in passes]==[8,0,0,0] and [mode_of(p["original_state"]) for p in passes]==MODES,"source_topology")
        folders={key:path.name for key,path in pairs.directory_map(tree,private,distinct).items()}
        counts=av.stage_parameter_records(exact,orphans,passes,table,private,folders)
        need(counts["original_variant_stages_with_parameter_records"]==74 and counts["resource_rebound_stages_verified_spirv_identical_excluding_debug"]==74 and counts["named_constant_buffer_candidate_stages_vulkan11_valid"]==74 and counts["distinct_original_parameter_blobs"]==46,"named_population")
        stage_rows=json.loads((private/"original-private-parameter-records.json").read_text())["stage_records"]
        need(len(stage_rows)==74,"stage_rows")
        def converted(v):return dict(v,program_ref=folders[v["program_ref"]])
        rows=[[] for _ in MODES]
        for i,p in enumerate(exact):
            rows[p["pass"]].append(helper.route_body(private,stage_rows,converted(p["vs"]),converted(p["fs"]),2*i,2*i+1))
        need([len(r) for r in rows]==COUNTS[0],"exact_rows")
        extended=[list(r) for r in rows];selected=[];removed=[]
        for i,o in enumerate(orphans):
            p,bit=pairs.choose(o,exact,parsed["m_KeywordNames"],distinct)
            js=[j for j,x in enumerate(exact) if x["fs"] is p["fs"] and x["pass"]==p["pass"] and x["subshader"]==p["subshader"]]
            need(len(js)==1 and p["pass"]==0,"projection_identity");j=js[0]
            selected.append(j);removed.append(bit)
            extended[0].append(helper.route_body(private,stage_rows,converted(p["vs"]),converted(p["fs"]),66+i,2*j+1))
        need(len(set(selected))==8 and len(set(removed))==1 and [len(r) for r in extended]==COUNTS[1] and all(extended[i][:len(r)]==r for i,r in enumerate(rows)),"projection_population")
        props=parsed["m_PropInfo"]["m_Props"];ranges=original_range_contract_safe_census(parsed)
        need(ranges["source_original_Range_nonzero_unused_fourth_lane_count"]==ranges["source_original_Range_inverted_lower_upper_count"]==0,"range_contract")
        layout,details=kr.shaderlab_layout(parsed,passes,expected_property_count=len(props),allow_out_of_range_defaults=ranges["source_original_Range_default_outside_lower_upper_count"]>0)
        need(details["original_render_states_serialized"]==4,"layout_states")
        shaders=[wrapper(layout,rows,0,private),wrapper(layout,extended,1,private)]
        saved.append((shaders,len(props),counts["named_constant_buffer_reflected_offsets_verified"]))
        return dict(source_stage_slots=74,source_unique_programs=58)
    with patch.object(second,"translate_tree",side_effect=recover):q=second.actual(a)
    need(q["source_candidate"]==prior["source_candidate"] and q["exact_priority_replay"] and q["original_source_unchanged"] and len(saved)==1,"source_replay")
    shaders,props,offsets=saved[0]
    need(not a.project.exists() and not a.project.is_symlink() and a.project.parent.is_dir(),"project")
    for d in ("Assets/Editor","Packages","ProjectSettings"):(a.project/d).mkdir(parents=True,exist_ok=False)
    for i,s in enumerate(shaders):(a.project/("Assets/GTNative%d.shader"%i)).write_bytes(s)
    request=json.dumps({"counts":COUNTS,"modes":MODES},sort_keys=True,separators=(",",":")).encode()
    (a.project/"GTNativeRequests.json").write_bytes(request)
    shutil.copyfile(EDITOR,a.project/"Assets/Editor/P05SecondUnityPairsProbe.cs")
    (a.project/"Packages/manifest.json").write_text('{"dependencies":{}}\n')
    (a.project/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    return dict(status="STAGED_P05_SECOND_UNITY_PAIRS",prior_named_pairs_run=49099509564,expected_routes=COUNTS,source_pass_modes=MODES,source_properties=props,
        source_stage_slots=74,source_unique_programs=58,named_reflected_offsets=offsets,host_entrypoints=[66,82],exact_bodies_unchanged_between_arms=True,
        shader_sha256=[sha(s) for s in shaders],request_sha256=sha(request),diagnostic_selectors_only=True,production=False,game=False,device=False,XAPK=False)

def inspect_arm(blob,arm,decoder,tmp):
    import UnityPy
    trees=[o.read_typetree() for o in UnityPy.load(blob).objects if o.type.name=="Shader"]
    ts=[t for t in trees if t["m_ParsedForm"]["m_Name"]==NAMES[arm]]
    need(len(ts)==1 and list(ts[0]["platforms"])==[18],"shader_platform")
    t=ts[0];parsed=t["m_ParsedForm"];names=parsed["m_KeywordNames"]
    need(len(names)==len(set(names)) and len(names)<=256,"keyword_table")
    subs=parsed["m_SubShaders"];need(len(subs)==1 and len(subs[0]["m_Passes"])==4,"pass_count")
    [(platform,segments)]=list(decoded_platforms(t));need(platform==18,"platform")
    entries=records(segments);cache={};observations=[];by={}
    for p,item in enumerate(subs[0]["m_Passes"]):
        need(mode_of(item["m_State"])==MODES[p] and item["m_Type"]==0,"pass_state")
        keys={frozenset(selector(p,i)):i for i in range(COUNTS[arm][p])}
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
        both=sum((p,i,0) in by and (p,i,4) in by for i in range(COUNTS[arm][p]))
        observations.append(dict(pass_ordinal=p,both_stages=both,extra_vs=len(extras[0]),extra_fs=len(extras[1]),rows_without_execution_model=missing))
    return observations,by

def verify(a):
    st=json.loads(a.staged.read_text())
    need(st["status"]=="STAGED_P05_SECOND_UNITY_PAIRS" and st["expected_routes"]==COUNTS and st["exact_bodies_unchanged_between_arms"],"stage_receipt")
    need(sha((a.project/"GTNativeRequests.json").read_bytes())==st["request_sha256"],"request_sha")
    u=json.loads((a.project/"ProbeResults/gt-native-editor.json").read_text())
    need(u["unityVersion"]=="2021.3.45f2" and u["androidVulkanOnly"] and u["requestSha256"]==st["request_sha256"] and len(u["arms"])==2 and not u["variantCollectionCreated"],"editor_receipt")
    arms=[];maps=[]
    with tempfile.TemporaryDirectory(prefix="gt-second-decode-",dir=a.out.parent) as td:
        for arm,r in enumerate(u["arms"]):
            src=a.project/("Assets/GTNative%d.shader"%arm)
            need(r["arm"]==arm and r["shaderSha256"]==st["shader_sha256"][arm]==sha(src.read_bytes()),"shader_sha")
            if not r["compiled"]:
                arms.append(dict(arm=arm,compiled=False,errors=r["errors"],checkpoint=r["checkpoint"] if r["checkpoint"] in ("import","build","check") else "unknown"));maps.append({});continue
            data=(a.project/("ProbeResults/Private%d/gt-native%d"%(arm,arm))).read_bytes()
            need(0<len(data)<=256*1024*1024 and sha(data)==r["bundleSha256"] and r["errors"]==0,"bundle_sha")
            rows,by=inspect_arm(data,arm,a.decoder,Path(td));maps.append(by)
            arms.append(dict(arm=arm,compiled=True,errors=0,passes=rows))
    common=set(maps[0])&set(maps[1]);equal=sum(maps[0][k]==maps[1][k] for k in common)
    full=all(x["compiled"] and [r["both_stages"] for r in x["passes"]]==COUNTS[i] and all(r["extra_vs"]==r["extra_fs"]==0 and r["rows_without_execution_model"]==[0,0] for r in x["passes"]) for i,x in enumerate(arms))
    return dict(status="OBSERVED_P05_SECOND_UNITY_PAIRS",prior_named_pairs_run=49099509564,unity_version=u["unityVersion"],android_vulkan_only=True,arms=arms,common_route_stage_entries=len(common),equal_debug_stripped_module_sets=equal,different_debug_stripped_module_sets=len(common)-equal,both_full_exact=full,source_stage=st,diagnostic_selectors_only=True,original_stage_sharing_verified=False,original_runtime_keyword_mapping_verified=False,same_export_guid_verified=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    pairs.selftest();previous()
    assert selector(3,0)==[] and selector(3,3)==["GT_ORIGINAL_921_P3_V3"]
    assert len({tuple(selector(0,i)) for i in range(16)})==16
    assert "#error Unmapped_original_keyword_set" in helper.block(3,[dict(keywords=[],body="a"),dict(keywords=["x"],body="b")],False)
    print("GT_P05_SECOND_UNITY_PAIRS_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.project.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-second-unity-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_SECOND_UNITY_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"named_receipt","named_scope","route_replay","translation_replay","table","source_topology","named_population","stage_rows","exact_rows","projection_identity","projection_population","range_contract","layout_states","layout","wrapper","source_replay","project","shader_platform","keyword_table","pass_count","platform","pass_state","vertex_rows","row_identity","stage_receipt","request_sha","editor_receipt","shader_sha","bundle_sha","paths"}
        print("GT_P05_SECOND_UNITY_BLOCKED type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
