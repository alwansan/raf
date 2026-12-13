#!/usr/bin/env python3
"""Exact source-specialized ShadowCaster body routing after a constant mask projection.
No new material keyword, source bit substitution, runtime or player claim.
The admitted hybrid shader must replay byte-for-byte before changing one pass.
"""
import argparse,contextlib,json,re,tempfile
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_second_weighted_residual_hybrid_routes as hybrid
from scripts import gt_p05_second_weighted_residual_unity_pairs as prior
from scripts import gt_p05_top_weighted_residual_engine_pragma as public
from scripts import gt_original_921_keyword_routes as kr
from scripts import gt_original_921_shaderlab as sl
from tools.gt_top_engine_orphan_routes.audit import keywords

need=prior.need
sha=prior.sha
COUNTS=hybrid.COUNTS
MODES=hybrid.MODES
PROOF=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-second-weighted-residual-hybrid-routes-actual-49106991757.json")

def previous():
    expected=hybrid.previous()
    r=json.loads(PROOF.read_text());q=r["observed"];st=q["source_stage"]
    need(r["run"]==49106991757 and r["head"]=="dc5ac921458bd4a08689a060e7c1d6c374332178" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"],"hybrid_receipt")
    need(q["both_full_exact"] and q["three_native_passes_module_parity"] and q["common_route_stage_entries"]==q["equal_debug_stripped_module_sets"]==82 and q["different_debug_stripped_module_sets"]==0 and q["shadowcaster_native_mapping_blocked"],"hybrid_scope")
    need(st["shadow_source_mask_shape"]==dict(always_enabled_count=1,keyword_count=4,unknown_always_enabled=True,unknown_enabled_route_count=4) and st["shadowcaster_selector_only"] and st["shader_sha256"][1]==expected["shader_sha256"][1],"fixed_bit_scope")
    return st

def projection(full,public_names):
    sets=[frozenset(k) for k in full]
    need(len(sets)==4 and len(set(sets))==4,"shadow_population")
    universe=set.union(*(set(k) for k in sets));common=set.intersection(*(set(k) for k in sets));fixed=universe-set(public_names)
    need(len(universe)==4 and len(fixed)==1 and common==fixed and "INSTANCING_ON" in universe,"fixed_bit_scope")
    projected=[sorted(k-fixed) for k in sets]
    need(len({tuple(k) for k in projected})==4 and all(set(k)<=public_names for k in projected) and all(set(k)|fixed==set(old) for k,old in zip(projected,sets,strict=True)),"nonbijective_projection")
    return projected

def shadow_block(bodies,keys):
    need(len(bodies)==len(keys)==4 and len({tuple(k) for k in keys})==4,"shadow_population")
    universe=sorted(set().union(*(set(k) for k in keys)))
    need(len(universe)==3 and "INSTANCING_ON" in universe and set(universe)<=public.PUBLIC,"public_projection")
    # The source bit was always set on these already-compiled original DXBC
    # bodies. Remove it only from the route predicate, not from body data.
    body=kr.routed_stage([dict(enabled=k,program=i) for i,k in enumerate(keys)],universe,{i:b for i,b in enumerate(bodies)})
    need(body.count("#error Unmapped_original_keyword_set")==1,"route_guard")
    return "\n".join(["HLSLPROGRAM","#pragma target 5.0","#pragma vertex gt_vs_main","#pragma fragment gt_fs_main","#pragma use_dxc vulkan","#pragma multi_compile_shadowcaster","#pragma multi_compile_instancing",body,"ENDHLSL"])

def stage(a):
    expected=previous();cap={}
    rec=prior.av.stage_parameter_records;lay=prior.kr.shaderlab_layout;wrap=prior.wrapper
    def capture_records(exact,orphans,passes,table,private,folders,**kw):
        q=rec(exact,orphans,passes,table,private,folders,**kw)
        need("exact" not in cap,"duplicate_records")
        cap["exact"]=exact
        return q
    def capture_layout(parsed,passes,**kw):
        need("parsed" not in cap,"duplicate_layout")
        cap["parsed"]=parsed
        return lay(parsed,passes,**kw)
    def capture_wrapper(layout,rows,arm,private):
        b=wrap(layout,rows,arm,private)
        if arm==1:
            need("bodies" not in cap and len(rows[3])==4,"shadow_population")
            cap["bodies"]=list(rows[3]);cap["private"]=private
        return b
    with patch.object(prior.av,"stage_parameter_records",side_effect=capture_records),patch.object(prior.kr,"shaderlab_layout",side_effect=capture_layout),patch.object(prior,"wrapper",side_effect=capture_wrapper):
        st=hybrid.stage(a)
    need(st==expected,"hybrid_replay")
    names=cap["parsed"]["m_KeywordNames"];full=[]
    for p in cap["exact"]:
        if p["pass"]!=3:continue
        v=keywords(p["vs"],names);f=keywords(p["fs"],names)
        need(v==f,"shadow_exact_pair")
        full.append(sorted(v))
    keys=projection(full,public.PUBLIC)
    a0=a.project/"Assets/GTNative0.shader";a1=a.project/"Assets/GTNative1.shader"
    need([sha(p.read_bytes()) for p in (a0,a1)]==expected["shader_sha256"],"hybrid_sha")
    request=a.project/"GTNativeRequests.json";data=request.read_bytes();need(sha(data)==expected["request_sha256"],"hybrid_request")
    req=json.loads(data);need(req["counts"]==COUNTS and req["modes"]==MODES and req["keys"][3]==[prior.selector(3,i) for i in range(4)],"selector_scope")
    text=a0.read_text(encoding="utf-8")
    blocks=list(re.finditer(r"(?ms)^HLSLPROGRAM\n.*?^ENDHLSL$",text));need(len(blocks)==4,"pass_blocks")
    m=blocks[3];new=shadow_block(cap["bodies"],keys)
    need(new!=m.group(),"unchanged_shadow")
    updated=text[:m.start()]+new+text[m.end():]
    check=list(re.finditer(r"(?ms)^HLSLPROGRAM\n.*?^ENDHLSL$",updated))
    need(len(check)==4 and [x.group() for x in check[:3]]==[x.group() for x in blocks[:3]] and updated[:check[3].start()]+m.group()+updated[check[3].end():]==text,"sole_pass_delta")
    req["keys"][3]=keys
    sl.verify_entrypoints(updated,cap["private"],routes=req["keys"])
    a0.write_bytes(updated.encode());raw=json.dumps(req,sort_keys=True,separators=(",",":")).encode();request.write_bytes(raw)
    return dict(status="STAGED_P05_SECOND_FIXED_SHADOW_NATIVE",prior_hybrid_run=49106991757,exact_hybrid_candidate_replay=True,explicit_control_unchanged=True,exact_source_bodies_retained=True,first_three_passes_byte_identical=True,sole_shadow_program_delta=True,source_exact_pairs=33,source_projected_pairs=8,source_shadow_exact_pairs=4,source_shadow_fixed_bit_count=1,source_shadow_public_keyword_count=3,shadow_projection_bijective=True,source_bit_present_in_all_four=True,expected_routes=COUNTS,native_pass_count=4,host_entrypoints=82,shader_sha256=[sha(a0.read_bytes()),sha(a1.read_bytes())],request_sha256=sha(raw),production=False,game=False,device=False,XAPK=False)

def verify(a):
    expected=previous();st=json.loads(a.staged.read_text())
    need(st["status"]=="STAGED_P05_SECOND_FIXED_SHADOW_NATIVE" and st["expected_routes"]==COUNTS and st["shader_sha256"][1]==expected["shader_sha256"][1] and st["shadow_projection_bijective"],"stage_receipt")
    raw=(a.project/"GTNativeRequests.json").read_bytes();need(sha(raw)==st["request_sha256"],"request_sha")
    req=json.loads(raw);need(req["counts"]==COUNTS and req["modes"]==MODES and [len(x) for x in req["keys"]]==COUNTS and len(set().union(*(set(k) for k in req["keys"][3])))==3,"request_scope")
    u=json.loads((a.project/"ProbeResults/gt-native-editor.json").read_text())
    need(u["unityVersion"]=="2021.3.45f2" and u["androidVulkanOnly"] and u["requestSha256"]==st["request_sha256"] and len(u["arms"])==2 and not u["variantCollectionCreated"],"editor_receipt")
    arms=[];maps=[]
    with tempfile.TemporaryDirectory(prefix="gt-fixed-shadow-decode-",dir=a.out.parent) as td:
        for i,r in enumerate(u["arms"]):
            src=a.project/("Assets/GTNative%d.shader"%i)
            need(r["arm"]==i and r["shaderSha256"]==st["shader_sha256"][i]==sha(src.read_bytes()),"shader_sha")
            if not r["compiled"]:
                arms.append(dict(arm=i,compiled=False,errors=r["errors"],checkpoint=r["checkpoint"] if r["checkpoint"] in ("import","build","check") else "unknown"));maps.append({});continue
            data=(a.project/("ProbeResults/Private%d/gt-native%d"%(i,i))).read_bytes()
            need(0<len(data)<=256*1024*1024 and sha(data)==r["bundleSha256"] and r["errors"]==0,"bundle_sha")
            rows,by=hybrid.inspect(data,i,req,a.decoder,Path(td))
            for p in rows:p["native_keyword_routing"]=i==0
            arms.append(dict(arm=i,compiled=True,errors=0,passes=rows));maps.append(by)
    full=all(x["compiled"] and [p["both_stages"] for p in x["passes"]]==COUNTS and all(p["extra_vs"]==p["extra_fs"]==0 and p["rows_without_execution_model"]==[0,0] for p in x["passes"]) for x in arms)
    common=set(maps[0])&set(maps[1]);equal=sum(maps[0][k]==maps[1][k] for k in common)
    per=[dict(pass_ordinal=p,common=sum(k[0]==p for k in common),equal=sum(k[0]==p and maps[0][k]==maps[1][k] for k in common)) for p in range(4)]
    return dict(status="OBSERVED_P05_SECOND_FIXED_SHADOW_NATIVE",source_stage=st,unity_version=u["unityVersion"],android_vulkan_only=True,arms=arms,both_full_exact=full,common_route_stage_entries=len(common),equal_debug_stripped_module_sets=equal,different_debug_stripped_module_sets=len(common)-equal,per_pass_module_parity=per,shadow_projected_native_module_parity=bool(full and per[3]["common"]==per[3]["equal"]==8),all_four_native_passes_module_parity=bool(full and len(common)==equal==82),original_shadow_serialized_keyword_identity_verified=False,original_runtime_keyword_mapping_verified=False,original_stage_sharing_verified=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();hybrid.selftest()
    f=[["FIXED","SHADOWS_DEPTH"],["FIXED","SHADOWS_CUBE"],["FIXED","SHADOWS_DEPTH","INSTANCING_ON"],["FIXED","SHADOWS_CUBE","INSTANCING_ON"]]
    q=projection(f,public.PUBLIC)
    need(len({tuple(k) for k in q})==4 and all("FIXED" not in k for k in q),"projection_control")
    for bad in ([f[0],f[0],f[2],f[3]], [f[0],f[1],f[2],["SHADOWS_CUBE","INSTANCING_ON"]]):
        try:projection(bad,public.PUBLIC)
        except ValueError:pass
        else:raise AssertionError("invalid_projection_accepted")
    need(shadow_block(["a","b","c","d"],q).count("#error Unmapped_original_keyword_set")==1,"guard_control")
    print("GT_P05_SECOND_FIXED_SHADOW_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.project.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-second-fixed-shadow-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_SECOND_FIXED_SHADOW_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"hybrid_receipt","hybrid_scope","fixed_bit_scope","shadow_population","nonbijective_projection","public_projection","route_guard","duplicate_records","duplicate_layout","hybrid_replay","shadow_exact_pair","hybrid_sha","hybrid_request","selector_scope","pass_blocks","unchanged_shadow","sole_pass_delta","stage_receipt","request_sha","request_scope","editor_receipt","shader_sha","bundle_sha","paths"}
        print("GT_P05_SECOND_FIXED_SHADOW_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
