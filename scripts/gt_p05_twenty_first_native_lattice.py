#!/usr/bin/env python3
"""Measure the Unity-emitted public keyword lattice of rank21 with authored marker bodies.
Reproduce exact blocked source candidate first. Never admit unknown original routes.
The original stage bodies are removed from both shaders before Unity import.
"""
import argparse, contextlib, json, re, tempfile
from pathlib import Path
from scripts import gt_p05_twenty_first_weighted_residual_native_original_name as native
from scripts import gt_p05_twenty_first_native_mask_repair as repair

need=native.need
sha=native.sha
PROOF=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-twenty-first-native-mask-repair-actual-49241801378.json")
COUNTS=native.COUNTS
MODES=native.MODES

def previous():
    repair.previous()
    r=json.loads(PROOF.read_text());q=r["observed"];s=q["source_stage"]
    need(r["run"]==49241801378 and r["head"]=="1064c62c455c6a247b8a03790fa94eeccdfb7e78" and r["conclusion"]=="success" and r["candidate_admission"]=="blocked" and r["actual_observed"] and r["artifact_api_and_upload_log_digest_agree"] and r["independent_aggregate_pass"] and r["cleanup_pass"],"prior_receipt")
    b=r["blocker"]
    need(b["guard"]=="Unmapped_original_keyword_set" and b["guard_log_occurrences"]==2 and b["pass"]=="ForwardBase" and b["stage"]=="Vertex" and b["logged_public_enabled_keywords"]==["DIRECTIONAL","VERTEXLIGHT_ON"] and not b["all_extra_masks_verified"],"prior_guard")
    need(not q["arms"][0]["compiled"] and q["arms"][0]["errors"]==1 and q["arms"][0]["checkpoint"]=="check" and q["arms"][1]["compiled"] and [p["both_stages"] for p in q["arms"][1]["passes"]]==COUNTS and not q["both_full_exact"] and not q["all_three_native_passes_module_parity"] and s["source_properties"]==6 and q["fixed_shadow_bit_projection_verified"] and s["source_body_unchanged_by_projection"] and r["diagnostic"]["stage"]==s,"prior_scope")
    return s,r["diagnostic"]

def logged_mask(keys):
    universe=sorted(set().union(*(set(k) for k in keys)))
    target={"DIRECTIONAL","VERTEXLIGHT_ON"}
    need(len(universe)==4 and set(universe)<=native.public.PUBLIC and len(keys)==6,"logged_scope")
    inside=target<=set(universe)
    return dict(logged_mask_inside_source_universe=inside,logged_mask_is_expected=target in [set(k) for k in keys],logged_mask=sum(1<<i for i,k in enumerate(universe) if k in target) if inside else None)

def marker_body(names):
    need(len(names)<=21 and len(set(names))==len(names) and all(re.fullmatch(r"[A-Z][A-Z0-9_]*",k) for k in names),"marker_names")
    lines=[]
    for i,k in enumerate(names):
        lines.extend(("#if defined("+k+")","#define GT_MARK_%d %d.0"%(i,1<<i),"#else","#define GT_MARK_%d 0.0"%i,"#endif"))
    expr="+".join("GT_MARK_%d"%i for i in range(len(names))) or "0.0"
    lines.extend(("float gt_marker_code(){return ("+expr+")/%d.0; "%(1<<len(names))+"}","float4 gt_vs_main(float4 p:POSITION):SV_POSITION { p.x+=gt_marker_code()*0.01; return p; }","float4 gt_fs_main():SV_Target { return float4(gt_marker_code(),0.25,0.5,1.0); }"))
    return "\n".join(lines)

def replace_blocks(text,keys,arm):
    pattern=r"(?ms)^HLSLPROGRAM\n(.*?)^ENDHLSL$"
    blocks=re.findall(pattern,text)
    need(len(blocks)==len(COUNTS),"marker_blocks")
    n=0
    def sub(m):
        nonlocal n
        p=n;n+=1
        old=m.group(1);lines=old.splitlines()
        pragmas=[]
        for line in lines:
            if line.startswith("#pragma "):pragmas.append(line)
            else:break
        need(len(pragmas)>=5 and "#pragma vertex gt_vs_main" in pragmas and "#pragma fragment gt_fs_main" in pragmas and "#pragma use_dxc vulkan" in pragmas and old.count("#error Unmapped_original_keyword_set")==1,"marker_pragmas")
        if arm==0:
            expected=set().union(*(set(k) for k in keys[p]))
            need(expected<=native.public.PUBLIC,"marker_public")
            need("#pragma "+["multi_compile_fwdbase","multi_compile_fwdadd","multi_compile_shadowcaster"][p] in pragmas,"marker_native_pragma")
            names=sorted(native.public.PUBLIC)
        else:
            names=sorted(set().union(*(set(native.prior.selector(p,i)) for i in range(COUNTS[p]))))
            need(any(x.startswith("#pragma multi_compile __ ") for x in pragmas),"marker_control_pragma")
        return "HLSLPROGRAM\n"+"\n".join(pragmas)+"\n"+marker_body(names)+"\nENDHLSL"
    result=re.sub(pattern,sub,text)
    need(n==len(COUNTS) and "#error Unmapped_original_keyword_set" not in result and result.count("float gt_marker_code()")==len(COUNTS) and re.sub(pattern,"<GT_BLOCK>",result)==re.sub(pattern,"<GT_BLOCK>",text),"marker_layout")
    return result

def stage(a):
    expected,diagnostic=previous()
    with tempfile.TemporaryDirectory(prefix="gt-rank21-exact-stage-",dir=a.out.parent) as td:
        b=argparse.Namespace(**vars(a));b.staged=Path(td)/"original-stage.json"
        q=repair.actual(b)
        need(q==diagnostic and q["candidate_stage_ready"],"exact_blocked_candidate_replay")
        s=json.loads(b.staged.read_text());need(s==expected,"exact_blocked_candidate_replay")
    raw=(a.project/"GTNativeRequests.json").read_bytes();need(sha(raw)==s["request_sha256"],"request_sha")
    req=json.loads(raw)
    need(req["counts"]==COUNTS and req["modes"]==MODES and [len(k) for k in req["keys"]]==COUNTS and [len(set().union(*(set(x) for x in k))) for k in req["keys"]]==[4,5,2],"request_scope")
    digests=[]
    for i in range(2):
        path=a.project/("Assets/GTNative%d.shader"%i);old=path.read_bytes()
        need(sha(old)==s["shader_sha256"][i],"shader_sha")
        new=replace_blocks(old.decode(),req["keys"],i).encode()
        need(new!=old,"marker_unchanged")
        path.write_bytes(new);digests.append(sha(new))
    need(sorted(p.name for p in (a.project/"Assets").glob("*.shader"))==["GTNative0.shader","GTNative1.shader"],"marker_asset_scope")
    return dict(status="STAGED_P05_RANK21_NATIVE_LATTICE",prior_blocked_run=49241801378,exact_prior_blocked_candidate_replay=True,request_sha256=s["request_sha256"],source_candidate_sha256=s["shader_sha256"],marker_sha256=digests,expected_routes=COUNTS,source_keyword_universe_sizes=[4,5,2],original_nonprogram_layout_preserved=True,exact_pragmas_preserved=True,authored_marker_bodies_only=True,original_programs_staged_in_unity=False,original_shader_guard_not_changed=True,**logged_mask(req["keys"][0]),production=False,game=False,device=False,XAPK=False)

def summarize(expected,seen,universe):
    expected=set(expected);v,f=map(set,seen);both=v&f
    need(all(k<=universe for k in expected),"expected_universe")
    names=sorted(universe);mask=lambda k:sum(1<<i for i,n in enumerate(names) if n in k)
    outside=(v|f)-expected
    inside=sorted(mask(k) for k in outside if k<=universe)
    return dict(expected=len(expected),vertex_rows=len(v),fragment_rows=len(f),common_rows=len(both),expected_both=len(both&expected),expected_missing=len(expected-both),extra_vertex=len(v-expected),extra_fragment=len(f-expected),extra_both=len(both-expected),unexpected_outside_universe=sum(not k<=universe for k in outside),anonymous_expected_masks=sorted(mask(k) for k in expected),anonymous_extra_inside_universe_masks=inside,anonymous_missing_masks=sorted(mask(k) for k in expected-both),extra_instancing_masks=sum("INSTANCING_ON" in k for k in outside))

def inspect(blob,arm,req,decoder,tmp,name):
    import UnityPy
    trees=[o.read_typetree() for o in UnityPy.load(blob).objects if o.type.name=="Shader"]
    trees=[t for t in trees if t["m_ParsedForm"]["m_Name"]==name]
    need(len(trees)==1 and list(trees[0]["platforms"])==[18],"shader_platform")
    t=trees[0];parsed=t["m_ParsedForm"];names=parsed["m_KeywordNames"]
    need(len(names)==len(set(names)) and len(names)<=256,"keyword_table")
    subs=parsed["m_SubShaders"];need(len(subs)==1 and len(subs[0]["m_Passes"])==len(COUNTS),"pass_count")
    [(plat,segments)]=list(native.decoded_platforms(t));need(plat==18,"platform")
    entries=native.records(segments);cache={};out=[]
    for p,item in enumerate(subs[0]["m_Passes"]):
        need(native.mode_of(item["m_State"])==MODES[p] and item["m_Type"]==0,"pass_state")
        exp={frozenset(k) for k in (req["keys"][p] if arm==0 else [native.prior.selector(p,i) for i in range(COUNTS[p])])}
        universe=set().union(*exp);need(len(exp)==COUNTS[p],"key_count")
        vs=native.stage_variants(item["progVertex"]);fs=native.stage_variants(item["progFragment"]);need(bool(vs),"vertex_rows")
        seen=[set(),set()];missing=[0,0]
        for j,stage_rows in enumerate((vs,fs or vs)):
            model=(0,4)[j]
            for _,_,row in stage_rows:
                ix=row["m_BlobIndex"];idx=row["m_KeywordIndices"]
                need(type(ix) is int and 0<=ix<len(entries) and type(idx) is list and len(idx)==len(set(idx)) and all(type(i) is int and 0<=i<len(names) for i in idx) and not row.get("m_GlobalKeywordIndices") and not row.get("m_LocalKeywordIndices"),"row_identity")
                key=frozenset(names[i] for i in idx)
                if ix not in cache:cache[ix]=native.helper.decoded_modules(entries[ix][1],decoder,tmp)
                if not cache[ix][model]:missing[j]+=1;continue
                seen[j].add(key)
        need(len(seen[0]|seen[1])<=256,"mask_budget")
        out.append(dict(pass_ordinal=p,rows_without_execution_model=missing,**summarize(exp,seen,universe)))
    return out

def verify(a):
    previous();s=json.loads(a.staged.read_text())
    need(s["status"]=="STAGED_P05_RANK21_NATIVE_LATTICE" and s["exact_prior_blocked_candidate_replay"] and s["authored_marker_bodies_only"] and s["exact_pragmas_preserved"],"stage_receipt")
    raw=(a.project/"GTNativeRequests.json").read_bytes();need(sha(raw)==s["request_sha256"],"request_sha")
    req=json.loads(raw);need(req["counts"]==COUNTS and req["modes"]==MODES and [len(x) for x in req["keys"]]==COUNTS and all(s[k]==v for k,v in logged_mask(req["keys"][0]).items()),"request_scope")
    u=json.loads((a.project/"ProbeResults/gt-native-editor.json").read_text())
    need(u["unityVersion"]=="2021.3.45f2" and u["androidVulkanOnly"] and u["requestSha256"]==s["request_sha256"] and len(u["arms"])==2 and not u["variantCollectionCreated"],"editor_receipt")
    arms=[]
    with tempfile.TemporaryDirectory(prefix="gt-rank21-lattice-",dir=a.out.parent) as td:
        for i,r in enumerate(u["arms"]):
            raw_shader=(a.project/("Assets/GTNative%d.shader"%i)).read_bytes()
            need(r["arm"]==i and r["shaderSha256"]==s["marker_sha256"][i]==sha(raw_shader),"shader_sha")
            if not r["compiled"]:
                arms.append(dict(arm=i,compiled=False,errors=r["errors"],checkpoint=r["checkpoint"] if r["checkpoint"] in ("import","build","check") else "unknown"));continue
            data=(a.project/("ProbeResults/Private%d/gt-native%d"%(i,i))).read_bytes()
            need(0<len(data)<=256*1024*1024 and sha(data)==r["bundleSha256"] and r["errors"]==0,"bundle_sha")
            name=native.exported_shader_identity(raw_shader.decode());need(bool(name),"source_name")
            arms.append(dict(arm=i,compiled=True,errors=0,passes=inspect(data,i,req,a.decoder,Path(td),name)))
    complete=all(r["compiled"] for r in arms)
    control_exact=arms[1]["compiled"] and all(p["expected_missing"]==p["extra_vertex"]==p["extra_fragment"]==0 and p["rows_without_execution_model"]==[0,0] for p in arms[1]["passes"])
    native_extra=bool(arms[0]["compiled"] and any(p["extra_vertex"] or p["extra_fragment"] for p in arms[0]["passes"]))
    return dict(status="OBSERVED_P05_RANK21_NATIVE_LATTICE",source_stage=s,unity_version=u["unityVersion"],android_vulkan_only=True,arms=arms,both_marker_arms_compiled=complete,explicit_marker_control_exact=control_exact,native_marker_extra_routes_observed=native_extra,logged_mask_observed_extra=bool(arms[0]["compiled"] and s["logged_mask_inside_source_universe"] and not s["logged_mask_is_expected"] and s["logged_mask"] in arms[0]["passes"][0]["anonymous_extra_inside_universe_masks"]),original_candidate_guard_cause_proved=False,original_shader_native_repair_verified=False,original_runtime_keyword_mapping_verified=False,original_stage_sharing_verified=False,original_identifiers_published=False,original_payloads_published=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    repair.selftest();previous()
    e={frozenset(),frozenset({"DIRECTIONAL"})};x=frozenset({"DIRECTIONAL","INSTANCING_ON"})
    q=summarize(e,[e|{x},e|{x}],{"DIRECTIONAL","INSTANCING_ON"})
    assert q["expected_both"]==2 and q["extra_both"]==1 and q["anonymous_extra_inside_universe_masks"]==[3] and q["extra_instancing_masks"]==1
    q=summarize(e,[e,e-{frozenset()}|{frozenset({"POINT"})}],{"DIRECTIONAL"})
    assert q["expected_missing"]==1 and q["unexpected_outside_universe"]==1 and q["extra_fragment"]==1
    names=["DIRECTIONAL","INSTANCING_ON","LIGHTPROBE_SH","VERTEXLIGHT_ON"]
    keys=[[[k for i,k in enumerate(names) if m&(1<<i)] for m in (1,3,5,7,13,15)],[["DIRECTIONAL"],["POINT"],["SPOT"],["POINT_COOKIE"],["DIRECTIONAL_COOKIE"]],[["SHADOWS_DEPTH"],["SHADOWS_CUBE"]]]
    assert logged_mask(keys[0])==dict(logged_mask_inside_source_universe=True,logged_mask_is_expected=False,logged_mask=9)
    original='Shader "Fixture" {\n'+"\n".join((native.native_block(p,["private_fixture_%d"%i for i in range(c)],keys[p]) if p<2 else repair.shadow_block(["private_fixture_0","private_fixture_1"],keys[p])) for p,c in enumerate(COUNTS))+"\n}"
    result=replace_blocks(original,keys,0)
    need("private_fixture_" not in result and "#error Unmapped_original_keyword_set" not in result and result.count("#pragma skip_variants ")==2 and result.count("float gt_marker_code()")==3,"marker_fixture")
    for bad in (original.replace("#pragma vertex gt_vs_main","#pragma vertex wrong"),original.replace("#error Unmapped_original_keyword_set","#error wrong")):
        try:replace_blocks(bad,keys,0)
        except ValueError:pass
        else:raise AssertionError("bad marker input admitted")
    print("GT_P05_RANK21_NATIVE_LATTICE_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.project.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-rank21-native-lattice-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_RANK21_NATIVE_LATTICE_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        known={"prior_receipt","prior_scope","exact_blocked_candidate_replay","marker_names","marker_blocks","marker_pragmas","marker_public","marker_native_pragma","marker_control_pragma","marker_layout","marker_unchanged","request_sha","request_scope","expected_universe","shader_platform","keyword_table","pass_count","platform","pass_state","key_count","vertex_rows","row_identity","mask_budget","stage_receipt","editor_receipt","shader_sha","bundle_sha","source_name","paths"}
        print("GT_P05_RANK21_NATIVE_LATTICE_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in known else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
