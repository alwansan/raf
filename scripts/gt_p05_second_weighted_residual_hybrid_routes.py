#!/usr/bin/env python3
"""Rank-two exact source-body route comparison: three native passes + explicit
ShadowCaster control versus the admitted all-selector candidate. No native
ShadowCaster claim; fail closed on unmapped source keywords.
"""
import argparse,contextlib,json,re,tempfile
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_second_weighted_residual_unity_pairs as prior
from scripts import gt_p05_second_weighted_residual_property_join as properties
from scripts import gt_p05_top_weighted_residual_engine_pragma as public
from scripts import gt_p05_top_weighted_residual_native_routes as helper
from scripts import gt_original_921_keyword_routes as kr
from scripts import gt_original_921_shaderlab as sl
from scripts.w1_recover_depth_passes import stage_variants
from scripts.gt_keyword_candidate_plan import mode_of
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from tools.gt_top_engine_orphan_routes.audit import keywords

need=prior.need
sha=prior.sha
COUNTS=[16,13,8,4]
MODES=prior.MODES
PRAGMAS=["multi_compile_fwdbase","multi_compile_fwdadd_fullshadows","multi_compile_prepassfinal"]
PROOF=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-second-weighted-residual-property-join-actual-49106051354.json")
ENGINE=PROOF.parent/"p05-second-weighted-residual-engine-bundle-actual-49102431485.json"

def previous():
    st,_=properties.previous()
    p=json.loads(PROOF.read_text());q=p["observed"]
    need(p["run"]==49106051354 and p["head"]=="b27279aa89dfa7fc57e22344b163387770a38b26" and p["conclusion"]=="success" and p["independent_aggregate_pass"] and p["cleanup_pass"],"property_receipt")
    need(q["exact_prior_candidate_replay"] and q["material_declared_partition"]["matched"]==80 and q["declared_properties"]==16 and q["stage_records"]==74 and q["shadowcaster_native_mapping_blocked"],"property_scope")
    n=json.loads(ENGINE.read_text());rows={(r["pass_index"],r["arm"]):r["both_stages"] for r in n["observed"]["observations"]}
    need(n["run"]==49102431485 and n["conclusion"]=="success" and [rows[k]["paired_exact"] for k in ((0,1),(1,1),(2,1))]==[8,13,8] and rows[(0,1)]["projected_exact"]==8 and rows[(1,2)]["paired_missing"]==8 and all(rows[k]["outside_source_exact"]==0 for k in ((0,1),(1,1),(2,1))),"native_witness_scope")
    return st

def block(p,bodies,keys):
    need(0<=p<=2 and len(bodies)==len(keys)==COUNTS[p] and len({tuple(x) for x in keys})==len(keys),"route_population")
    universe=sorted(set().union(*(set(k) for k in keys)))
    need(set(universe)<=public.PUBLIC,"public_native_scope")
    text=kr.routed_stage([dict(enabled=k,program=i) for i,k in enumerate(keys)],universe,{i:b for i,b in enumerate(bodies)})
    need(text.count("#error Unmapped_original_keyword_set")==1,"route_guard")
    pragmas=["#pragma "+PRAGMAS[p]]
    if "INSTANCING_ON" in universe:pragmas.append("#pragma multi_compile_instancing")
    return "\n".join(["HLSLPROGRAM","#pragma target 5.0","#pragma vertex gt_vs_main","#pragma fragment gt_fs_main","#pragma use_dxc vulkan",*pragmas,text,"ENDHLSL"])

def stage(a):
    expected=previous();cap={};old_stage=prior.av.stage_parameter_records;old_layout=prior.kr.shaderlab_layout;old_wrap=prior.wrapper
    def capture_records(exact,orphans,passes,table,private,folders,**kwargs):
        q=old_stage(exact,orphans,passes,table,private,folders,**kwargs)
        need("exact" not in cap,"duplicate_records")
        cap.update(exact=exact,orphans=orphans)
        return q
    def capture_layout(parsed,passes,**kwargs):
        need("parsed" not in cap,"duplicate_layout");cap["parsed"]=parsed
        return old_layout(parsed,passes,**kwargs)
    def capture_wrapper(layout,rows,arm,private):
        base=old_wrap(layout,rows,arm,private)
        if arm!=1:return base
        names=cap["parsed"]["m_KeywordNames"];sets=[[] for _ in MODES]
        for p in cap["exact"]:
            vs=keywords(p["vs"],names);fs=keywords(p["fs"],names)
            need(vs==fs,"exact_keyword_pair");sets[p["pass"]].append(sorted(vs))
        need([len(x) for x in sets]==[8,13,8,4],"exact_population")
        for o in cap["orphans"]:
            need(o["pass"]==0,"projected_pass");sets[0].append(sorted(keywords(o["variant"],names)))
        need([len(x) for x in sets]==COUNTS and all(len({tuple(k) for k in x})==len(x) for x in sets),"projected_population")
        # ShadowCaster remains a selector-only diagnostic. Classify the source
        # mask structure without publishing its unrecognized keyword.
        sh=[set(k) for k in sets[3]];su=set.union(*sh);common=set.intersection(*sh)
        unknown=su-public.PUBLIC;need(len(su)==4 and len(unknown)==1,"shadow_scope")
        cap["shadow_shape"]=dict(keyword_count=4,always_enabled_count=len(common),unknown_always_enabled=unknown<=common,unknown_enabled_route_count=sum(unknown<=k for k in sh))
        keys=sets[:3]+[[prior.selector(3,i) for i in range(4)]]
        parts=layout.split("// Original stage programs attach here");need(len(parts)==5,"layout")
        text=parts[0]
        for p,bodies in enumerate(rows):
            text+=(block(p,bodies,keys[p]) if p<3 else helper.block(p,[dict(keywords=prior.selector(p,i),body=b) for i,b in enumerate(bodies)],False))+parts[p+1]
        for mode in MODES:text=text.replace('"LIGHTMODE" = "'+mode.upper()+'"','"LightMode" = "'+mode+'"')
        text,n=re.subn(r'(?m)^Shader "[^"\n]+" \{[ \t]*$',lambda _: 'Shader "'+prior.NAMES[0]+'" {',text,count=1)
        need(n==1 and text.count("#error Unmapped_original_keyword_set")==4 and len(text.encode())<=64*1024*1024,"wrapper")
        sl.verify_entrypoints(text,private,routes=keys)
        cap.update(hybrid=text.encode(),keys=keys)
        return base
    with patch.object(prior.av,"stage_parameter_records",side_effect=capture_records),patch.object(prior.kr,"shaderlab_layout",side_effect=capture_layout),patch.object(prior,"wrapper",side_effect=capture_wrapper):
        st=prior.stage(a)
    need(st==expected and "hybrid" in cap and "keys" in cap,"selector_replay")
    a0=a.project/"Assets/GTNative0.shader";a1=a.project/"Assets/GTNative1.shader"
    need(sha(a0.read_bytes())==expected["shader_sha256"][0] and sha(a1.read_bytes())==expected["shader_sha256"][1],"selector_bytes")
    a0.write_bytes(cap["hybrid"])
    req=dict(counts=COUNTS,modes=MODES,keys=cap["keys"])
    raw=json.dumps(req,sort_keys=True,separators=(",",":")).encode();(a.project/"GTNativeRequests.json").write_bytes(raw)
    return dict(status="STAGED_P05_SECOND_HYBRID_ROUTES",prior_selector_run=49101397850,prior_property_run=49106051354,prior_native_witness_run=49102431485,exact_selector_candidate_replay=True,exact_source_bodies_retained=True,expected_routes=COUNTS,native_pass_count=3,shadowcaster_selector_only=True,shadow_source_mask_shape=cap["shadow_shape"],source_exact_pairs=33,source_projected_pairs=8,host_entrypoints=82,shader_sha256=[sha(a0.read_bytes()),sha(a1.read_bytes())],request_sha256=sha(raw),production=False,game=False,device=False,XAPK=False)

def inspect(blob,arm,req,decoder,tmp):
    import UnityPy
    ts=[o.read_typetree() for o in UnityPy.load(blob).objects if o.type.name=="Shader"]
    ts=[t for t in ts if t["m_ParsedForm"]["m_Name"]==prior.NAMES[arm]]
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
        observations.append(dict(pass_ordinal=p,both_stages=both,extra_vs=len(extras[0]),extra_fs=len(extras[1]),rows_without_execution_model=missing,native_keyword_routing=arm==0 and p<3))
    return observations,by

def verify(a):
    expected=previous();st=json.loads(a.staged.read_text())
    need(st["status"]=="STAGED_P05_SECOND_HYBRID_ROUTES" and st["expected_routes"]==COUNTS and st["shader_sha256"][1]==expected["shader_sha256"][1] and st["shadowcaster_selector_only"],"stage_receipt")
    raw=(a.project/"GTNativeRequests.json").read_bytes();need(sha(raw)==st["request_sha256"],"request_sha")
    req=json.loads(raw);need(req["counts"]==COUNTS and req["modes"]==MODES and [len(x) for x in req["keys"]]==COUNTS,"request_scope")
    u=json.loads((a.project/"ProbeResults/gt-native-editor.json").read_text())
    need(u["unityVersion"]=="2021.3.45f2" and u["androidVulkanOnly"] and u["requestSha256"]==st["request_sha256"] and len(u["arms"])==2 and not u["variantCollectionCreated"],"editor_receipt")
    arms=[];maps=[]
    with tempfile.TemporaryDirectory(prefix="gt-second-hybrid-decode-",dir=a.out.parent) as td:
        for i,r in enumerate(u["arms"]):
            src=a.project/("Assets/GTNative%d.shader"%i)
            need(r["arm"]==i and r["shaderSha256"]==st["shader_sha256"][i]==sha(src.read_bytes()),"shader_sha")
            if not r["compiled"]:
                arms.append(dict(arm=i,compiled=False,errors=r["errors"],checkpoint=r["checkpoint"] if r["checkpoint"] in ("import","build","check") else "unknown"));maps.append({});continue
            data=(a.project/("ProbeResults/Private%d/gt-native%d"%(i,i))).read_bytes()
            need(0<len(data)<=256*1024*1024 and sha(data)==r["bundleSha256"] and r["errors"]==0,"bundle_sha")
            rows,by=inspect(data,i,req,a.decoder,Path(td));arms.append(dict(arm=i,compiled=True,errors=0,passes=rows));maps.append(by)
    full=all(x["compiled"] and [p["both_stages"] for p in x["passes"]]==COUNTS and all(p["extra_vs"]==p["extra_fs"]==0 and p["rows_without_execution_model"]==[0,0] for p in x["passes"]) for x in arms)
    common=set(maps[0])&set(maps[1]);equal=sum(maps[0][k]==maps[1][k] for k in common)
    per=[dict(pass_ordinal=p,common=sum(k[0]==p for k in common),equal=sum(k[0]==p and maps[0][k]==maps[1][k] for k in common)) for p in range(4)]
    return dict(status="OBSERVED_P05_SECOND_HYBRID_ROUTES",source_stage=st,unity_version=u["unityVersion"],android_vulkan_only=True,arms=arms,both_full_exact=full,common_route_stage_entries=len(common),equal_debug_stripped_module_sets=equal,different_debug_stripped_module_sets=len(common)-equal,per_pass_module_parity=per,
        three_native_passes_module_parity=bool(full and all(x["common"]==x["equal"]==2*COUNTS[i] for i,x in enumerate(per[:3]))),shadowcaster_native_mapping_blocked=True,original_runtime_keyword_mapping_verified=False,original_stage_sharing_verified=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();prior.selftest()
    assert PRAGMAS[1]=="multi_compile_fwdadd_fullshadows"
    assert prior.selector(3,0)==[] and len({tuple(prior.selector(3,i)) for i in range(4)})==4
    print("GT_P05_SECOND_HYBRID_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.project.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-second-hybrid-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_SECOND_HYBRID_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"property_receipt","property_scope","native_witness_scope","route_population","public_native_scope","route_guard","duplicate_records","duplicate_layout","exact_keyword_pair","exact_population","projected_pass","projected_population","shadow_scope","layout","wrapper","selector_replay","selector_bytes","shader_platform","keyword_table","pass_count","platform","pass_state","key_count","vertex_rows","row_identity","stage_receipt","request_sha","request_scope","editor_receipt","shader_sha","bundle_sha","paths"}
        print("GT_P05_SECOND_HYBRID_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
