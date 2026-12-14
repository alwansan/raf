#!/usr/bin/env python3
"""Unity Android Vulkan A/B of two source-authenticated varying-location edits.
Compile and inspect actual emitted shader modules. No player or pixel claim.
"""
import argparse,contextlib,json,re,subprocess,tempfile,traceback
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_varying_pin_witness as witness
from scripts import gt_p05_top_varying_unity_witness as old
from scripts.restore_builtin_shaders import exported_shader_identity
prior=witness.prior
native=witness.native
need=witness.need
sha=native.old.sha
PROOF=prior.contract.BASE/"p05-top-varying-pin-witness-actual-49181369434.json"
AFFECTED=[2,5]
COUNTS=[16,5,8]
PINNED="Hidden/GT/P05VaryingPinnedEngine"

def previous():
    witness.previous()
    r=json.loads(PROOF.read_text());q=r["observed"]
    need(r["run"]==49181369434 and r["head"]=="b7e8af87227b35c3360fef93409afd08d428d9e3" and r["conclusion"]=="success" and r["independent_aggregate_pass"] and r["cleanup_pass"],"pin_receipt")
    need(q["status"]=="OBSERVED_P05_TOP_VARYING_PIN_WITNESS" and q["exact_prior_interface_replay"] and q["attribute_only_source_delta_all"] and q["source_routes"]==len(q["rows"])==16 and q["host_pin_type_match_restored_routes"]==2 and [r["route_ordinal"] for r in q["rows"] if r["host_pin_type_match_restored"]]==AFFECTED,"pin_scope")
    need(all(r["comparisons"]["host_pinned"]["complete_scalar_vector_contract"] and r["comparisons"]["host_pinned"]["all_decoded_fragment_locations_type_match"] and r["comparisons"]["host_pinned"]["interpolation_decoration_differences"]==0 for r in q["rows"]),"pin_scope")
    return q

def renamed(text,old,new):
    h='Shader "'+old+'" {'
    j='Shader "'+new+'" {'
    need(text.count(h)==1 and j not in text and exported_shader_identity(text)==old,"shader_identity")
    out=text.replace(h,j,1)
    need(exported_shader_identity(out)==new and out.replace(j,h,1)==text,"shader_identity")
    return out

FAILURE=prior.contract.BASE/"p05-top-varying-unity-witness-failed-49182331276.json"
RETRY_FAILURE=prior.contract.BASE/"p05-top-varying-unity-verify-retry-failed-49183385071.json"

def failed_stage():
    previous();r=json.loads(FAILURE.read_text());s=r["observed_stage"]
    need(r["run"]==49182331276 and r["head"]=="bc3f1146861f4c604d1f673866e0fce89c84612e" and r["conclusion"]=="failure" and r["failed_step"]==7 and r["failed_phase"]=="verify" and r["failure_type"]=="TypeError" and r["editor_aggregate"]["arms"]==r["editor_aggregate"]["compiled"]==2 and r["cleanup_pass"] and not r["independent_aggregate_pass"] and not r["final_emitted_module_report_available"],"retry_receipt")
    need(s["status"]=="STAGED_P05_TOP_VARYING_UNITY_WITNESS" and s["exact_host_witness_replay"] and s["attribute_only_delta_except_diagnostic_name"] and s["changed_forwardbase_route_ordinals"]==AFFECTED and s["expected_routes"]==COUNTS,"retry_scope")
    second=json.loads(RETRY_FAILURE.read_text())
    need(second["run"]==49183385071 and second["head"]=="b898d0746f05cc998c375baf3571f73a1eeb404d" and second["conclusion"]=="failure" and second["failed_step"]==7 and second["failed_phase"]=="verify" and second["failure_type"]=="TypeError" and second["editor_aggregate"]["arms"]==second["editor_aggregate"]["compiled"]==2 and second["cleanup_pass"] and not second["independent_aggregate_pass"] and second["observed_stage"]==s and second["trace_frames"][-1]=={"file":"gt_p05_top_varying_unity_verify_retry.py","function":"verify","line":134},"second_retry_receipt")
    return s

def stage(a):
    expected=failed_stage()
    q=old.stage(a);need(q==expected,"exact_failed_stage_replay")
    return q

def run_tool(args):
    p=subprocess.run(args,capture_output=True,timeout=30)
    need(p.returncode==0,"module_tool")
    return p.stdout

def decode_interfaces(raw,decoder,tmp,interfaces):
    result={0:set(),4:set()}
    need(isinstance(raw,(bytes,bytearray,memoryview)),"raw_module_container")
    raw=bytes(raw)
    for module in native.bundle.unity_vulkan_modules(raw):
        module=bytes(module)
        if module[:4]==b"LOMS":
            p=subprocess.run([str(decoder)],input=module,capture_output=True,timeout=15)
            need(p.returncode==0,"smolv");module=p.stdout
        need(0<len(module)<=16*1024*1024,"module_extent")
        models=native.bundle.spirv_execution_models(module)
        need(len(models)==1 and models<={0,4},"module_model")
        model=next(iter(models));path=tmp/"module.spv";path.write_bytes(module)
        run_tool(["spirv-val","--target-env","vulkan1.1",str(path)])
        out=tmp/"nodebug.spv";out.unlink(missing_ok=True)
        run_tool(["spirv-opt","--strip-debug",str(path),"-o",str(out)])
        need(out.is_file(),"module_strip")
        digest=sha(out.read_bytes());result[model].add(digest)
        if (model,digest) not in interfaces:
            text=run_tool(["spirv-dis","--raw-id",str(path)]).decode("utf-8")
            try:parsed=prior.interface(text,"Vertex" if model==0 else "Fragment","Output" if model==0 else "Input")
            except ValueError as e:
                need(str(e) in ("duplicate_result","entry_model","duplicate_decoration"),"interface_parse")
                parsed=None
            interfaces[model,digest]=parsed
    return result

def inspect_arm_retry(blob,expected_name,request,decoder,tmp,interfaces):
    import UnityPy
    trees=[o.read_typetree() for o in UnityPy.load(blob).objects if o.type.name=="Shader"]
    ts=[t for t in trees if t["m_ParsedForm"]["m_Name"]==expected_name]
    need(len(ts)==1 and list(ts[0]["platforms"])==[18],"shader_platform")
    t=ts[0];parsed=t["m_ParsedForm"];names=parsed["m_KeywordNames"]
    need(len(names)==len(set(names)) and len(names)<=256,"keyword_table")
    subs=parsed["m_SubShaders"];need(len(subs)==1 and len(subs[0]["m_Passes"])==3,"pass_count")
    [(plat,segments)]=list(native.decoded_platforms(t));need(plat==18,"platform")
    entries=native.records(segments);cache={};observations=[];by={}
    for p,(row,pass_) in enumerate(zip(request["passes"],subs[0]["m_Passes"],strict=True)):
        need(native.mode_of(pass_["m_State"])==native.MODES[p] and pass_["m_Type"]==0,"pass_state")
        keys={frozenset(r["keywords"]):i for i,r in enumerate(row["routes"])}
        vs=native.stage_variants(pass_["progVertex"]);fs=native.stage_variants(pass_["progFragment"]);need(bool(vs),"vertex_rows")
        extras=[set(),set()];rows_count=[0,0];missing=[0,0]
        for j,stage in enumerate((vs,fs or vs)):
            model=(0,4)[j];rows_count[j]=len(stage)
            for _,_,v in stage:
                ix=v["m_BlobIndex"];idx=v["m_KeywordIndices"]
                need(type(ix) is int and 0<=ix<len(entries) and type(idx) is list and len(idx)==len(set(idx)) and all(type(i) is int and 0<=i<len(names) for i in idx) and not v.get("m_GlobalKeywordIndices") and not v.get("m_LocalKeywordIndices"),"row_identity")
                key=frozenset(names[i] for i in idx)
                if ix not in cache:cache[ix]=decode_interfaces(bytes(entries[ix][1]),decoder,tmp,interfaces)
                hashes=cache[ix][model]
                if not hashes:missing[j]+=1;continue
                if key not in keys:extras[j].add(key);continue
                by.setdefault((p,keys[key],model),set()).update(hashes)
        paired=sum((p,i,0) in by and (p,i,4) in by and not r["projected"] for i,r in enumerate(row["routes"]))
        projected=sum((p,i,0) in by and (p,i,4) in by and r["projected"] for i,r in enumerate(row["routes"]))
        observations.append(dict(pass_index=p,paired_both=paired,projected_both=projected,extra_vs=len(extras[0]),extra_fs=len(extras[1]),serialized_rows=rows_count,rows_without_execution_model=missing,combined_fragment_table=not fs))
    return observations,by,len(cache)

def pair_summary(vs,fs,interfaces):
    need(len(vs)*len(fs)<=256,"pair_budget")
    n=len(vs)*len(fs)
    complete=matches=mismatches=unknown=interp=0
    for v in vs:
        for f in fs:
            a=interfaces[0,v];b=interfaces[4,f]
            if a is None or b is None:unknown+=1;continue
            q=prior.comparison(a,b)
            if not q["complete_scalar_vector_contract"]:unknown+=1;continue
            complete+=1
            if q["all_decoded_fragment_locations_type_match"]:matches+=1
            else:mismatches+=1
            if q["interpolation_decoration_differences"]:interp+=1
    need(n==complete+unknown and complete==matches+mismatches,"pair_partition")
    return dict(vertex_module_count=len(vs),fragment_module_count=len(fs),pair_combinations=n,complete_combinations=complete,type_match_combinations=matches,type_mismatch_combinations=mismatches,unresolved_combinations=unknown,interpolation_difference_combinations=interp,all_combinations_complete_type_match=n>0 and matches==n)

def arm_path(project,arm,kind):
    need(type(arm) is int and arm in (0,1) and kind in ("shader","bundle"),"arm_path_scope")
    if kind=="shader":return project/"Assets"/f"GTNative{arm}.shader"
    return project/"ProbeResults"/f"Private{arm}"/f"gt-native{arm}"

def verify(a):
    expected=failed_stage();s=json.loads(a.staged.read_text());need(s==expected,"exact_failed_stage_replay")
    need(s["status"]=="STAGED_P05_TOP_VARYING_UNITY_WITNESS" and s["exact_host_witness_replay"] and s["changed_forwardbase_route_ordinals"]==AFFECTED and s["attribute_only_delta_except_diagnostic_name"] and s["identical_native_keyword_routes"],"stage_receipt")
    raw=(a.project/"GTNativeRequests.json").read_bytes();need(sha(raw)==s["request_sha256"],"request_sha")
    req=json.loads(raw);need([len(p["routes"]) for p in req["passes"]]==COUNTS,"request_scope")
    names=[native.NAMES[1],PINNED];shaders=[arm_path(a.project,i,"shader").read_bytes() for i in range(2)]
    need([sha(x) for x in shaders]==s["shader_sha256"] and [exported_shader_identity(x.decode()) for x in shaders]==names and native.sl.unity_varying_semantics(renamed(shaders[1].decode(),PINNED,names[0])).encode()==shaders[0],"shader_replay")
    u=json.loads((a.project/"ProbeResults/gt-native-editor.json").read_text())
    need(u["unityVersion"]=="2021.3.45f2" and u["androidVulkanOnly"] and u["requestSha256"]==s["request_sha256"] and len(u["arms"])==2 and not u["variantCollectionCreated"],"editor_receipt")
    reports=[];maps=[]
    with tempfile.TemporaryDirectory(prefix="gt-unity-varying-decode-",dir=a.out.parent) as td:
        for i,r in enumerate(u["arms"]):
            need(r["arm"]==i and r["shaderSha256"]==s["shader_sha256"][i],"shader_sha")
            if not r["compiled"]:
                reports.append(dict(arm=i,compiled=False,errors=r["errors"],checkpoint=r["checkpoint"] if r["checkpoint"] in ("import","build","check") else "unknown",full_native_route_population=False,forwardbase=[]))
                maps.append({});continue
            data=arm_path(a.project,i,"bundle").read_bytes()
            need(0<len(data)<=256*1024*1024 and sha(data)==r["bundleSha256"] and r["errors"]==0,"bundle_sha")
            interfaces={}
            # First run the already proven module decoder and route census
            # independently of the new varying analysis. Then extract interfaces
            # without monkeypatching the shared decoder. Require exact hash maps.
            with patch.object(native,"NAMES",[names[i],names[i]]):
                stable_rows,stable_by,_=native.inspect_arm(data,1,req,a.decoder,Path(td))
            rows,by,_=inspect_arm_retry(data,names[i],req,a.decoder,Path(td),interfaces)
            need(rows==stable_rows and by==stable_by,"stable_decoder_replay")
            full=all(p["paired_both"]+p["projected_both"]==COUNTS[j] and p["extra_vs"]==p["extra_fs"]==0 and p["rows_without_execution_model"]==[0,0] for j,p in enumerate(rows))
            route_reports=[]
            for j,k in enumerate(req["passes"][0]["routes"]):
                route_reports.append(dict(route_ordinal=j,projected=k["projected"],**pair_summary(by.get((0,j,0),set()),by.get((0,j,4),set()),interfaces)))
            reports.append(dict(arm=i,compiled=True,errors=0,full_native_route_population=full,passes=rows,forwardbase=route_reports))
            maps.append(by)
    full=all(r["compiled"] and r["full_native_route_population"] for r in reports)
    before=reports[0]["forwardbase"];after=reports[1]["forwardbase"]
    repaired=[];baseline_mismatches=[];regressed=[]
    if len(before)==len(after)==16:
        for j,(b,c) in enumerate(zip(before,after,strict=True)):
            if b["type_mismatch_combinations"]>0:
                baseline_mismatches.append(j)
                if c["all_combinations_complete_type_match"]:repaired.append(j)
            if b["all_combinations_complete_type_match"] and not c["all_combinations_complete_type_match"]:regressed.append(j)
    untouched={(p,i,m) for p,c in enumerate(COUNTS) for i in range(c) for m in (0,4) if p!=0 or i not in AFFECTED}
    common=untouched&set(maps[0])&set(maps[1])
    return dict(status="OBSERVED_P05_TOP_VARYING_UNITY_VERIFY_RETRY",prior_failed_run=49182331276,prior_retry_failed_run=49183385071,exact_failed_stage_replay=True,path_precedence_regression_control=True,stable_decoder_replay_each_compiled_arm=True,source_stage=s,unity_version=u["unityVersion"],android_vulkan_only=True,arms=reports,both_full_native_route_population=full,pinned_candidate_compiled=reports[1]["compiled"],baseline_mismatch_route_ordinals=baseline_mismatches,corrected_route_ordinals=repaired,regressed_route_ordinals=regressed,untouched_expected_module_entries=len(untouched),untouched_common_module_entries=len(common),untouched_debug_stripped_module_sets_equal=sum(maps[0][k]==maps[1][k] for k in common),actual_unity_emitted_two_route_type_repair_verified=bool(full and baseline_mismatches==repaired==AFFECTED and not regressed and all(c["all_combinations_complete_type_match"] for c in after)),actual_runtime_route_verified=False,actual_fragment_execution_verified=False,actual_visibility_verified=False,rgb_value_equivalence_verified=False,original_runtime_cause_verified=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    failed_stage();old.selftest()
    # Read actual fixture files using the very same path builder as verify().
    # Explicitly prove the former operator order raises the observed TypeError.
    with tempfile.TemporaryDirectory(prefix="gt-arm-path-fixture-") as td:
        root=Path(td)
        for i in (0,1):
            for kind,relative in (("shader",f"Assets/GTNative{i}.shader"),("bundle",f"ProbeResults/Private{i}/gt-native{i}")):
                expected=root/relative
                expected.parent.mkdir(parents=True,exist_ok=True)
                payload=(kind+str(i)).encode()
                expected.write_bytes(payload)
                need(arm_path(root,i,kind)==expected and arm_path(root,i,kind).read_bytes()==payload,"path_fixture")
        try:root/"Assets/GTNative%d.shader"%0
        except TypeError:pass
        else:raise AssertionError("old Path precedence not reproduced")
        for i,k in ((-1,"shader"),(2,"bundle"),(True,"shader"),(0,"other")):
            try:arm_path(root,i,k)
            except ValueError:pass
            else:raise AssertionError("invalid arm path accepted")
    print("GT_P05_TOP_VARYING_UNITY_PATH_CONTROLS_PASS")
    a='\n'.join(['OpEntryPoint Vertex %1 "main" %5','OpDecorate %5 Location 0','%2 = OpTypeFloat 32','%3 = OpTypeVector %2 4','%4 = OpTypePointer Output %3','%5 = OpVariable %4 Output'])
    v=prior.interface(a,"Vertex","Output")
    b=a.replace("Vertex","Fragment").replace("Output","Input")
    f=prior.interface(b,"Fragment","Input");bad=prior.interface(b.replace("Vector %2 4","Vector %2 3"),"Fragment","Input")
    inter={(0,"v"):v,(4,"f"):f,(4,"bad"):bad,(4,"unknown"):None}
    need(pair_summary({"v"},{"f"},inter)["all_combinations_complete_type_match"],"fixture")
    q=pair_summary({"v"},{"f","bad","unknown"},inter)
    need(q["pair_combinations"]==3 and q["type_match_combinations"]==q["type_mismatch_combinations"]==q["unresolved_combinations"]==1 and not q["all_combinations_complete_type_match"],"fixture")
    need(not pair_summary(set(),{"f"},inter)["all_combinations_complete_type_match"],"fixture")
    # Exercise the real independent route reader with authored typetree rows,
    # both execution models, and distinct native names. No original payload.
    import types
    q=dict(passes=[dict(routes=[dict(keywords=[],selector=[],projected=False)]) for _ in range(3)])
    tree=dict(platforms=[18],m_ParsedForm=dict(m_Name="fixture",m_KeywordNames=[],m_SubShaders=[dict(m_Passes=[dict(m_State={"fixture_mode":m},m_Type=0,progVertex="fixture_vs",progFragment="fixture_fs") for m in native.MODES])]))
    obj=types.SimpleNamespace(type=types.SimpleNamespace(name="Shader"),read_typetree=lambda:tree)
    import UnityPy
    row=dict(m_BlobIndex=0,m_KeywordIndices=[])
    with patch.object(UnityPy,"load",return_value=types.SimpleNamespace(objects=[obj])),patch.object(native,"decoded_platforms",return_value=[(18,[])]),patch.object(native,"records",return_value=[(0,b"fixture")]),patch.object(native,"mode_of",side_effect=lambda x:x["fixture_mode"]),patch.object(native,"stage_variants",return_value=[(0,0,row)]),patch.dict(globals(),{"decode_interfaces":lambda raw,decoder,tmp,interfaces:{0:{"v"},4:{"f"}}}):
        rr,by,n=inspect_arm_retry(b"fixture","fixture",q,None,None,{})
        need(len(rr)==3 and all(x["paired_both"]==1 and x["projected_both"]==0 and x["extra_vs"]==x["extra_fs"]==0 for x in rr) and len(by)==6 and n==1,"reader_fixture")
    print("GT_P05_TOP_VARYING_UNITY_VERIFY_RETRY_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.project.is_absolute() and a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-top-varying-unity-verify-retry-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_VARYING_UNITY_VERIFY_RETRY_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"pin_receipt","pin_scope","shader_identity","population","route_identity","projection","route_population","attribute_only","delta_scope","baseline_block","exact_reverse","exact_host_witness_replay","source_replay","module_tool","smolv","module_extent","module_model","module_strip","interface_parse","pair_budget","pair_partition","stage_receipt","request_sha","request_scope","shader_replay","editor_receipt","shader_sha","bundle_sha","paths","retry_receipt","retry_scope","exact_failed_stage_replay","raw_module_container","stable_decoder_replay","reader_fixture","second_retry_receipt","arm_path_scope","path_fixture"}
        print("GT_P05_TOP_VARYING_UNITY_VERIFY_RETRY_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        # Only fixed, reviewed source basenames, line numbers and identifier
        # function names; never print exception text, locals, code lines or paths.
        names={"gt_p05_top_varying_unity_verify_retry.py","gt_p05_top_varying_unity_witness.py","gt_p05_top_stage_interface.py","gt_p05_top_weighted_residual_native_routes.py","gt_verify_921_shader_bundle.py","w1_recover_graphics_programs.py","w1_recover_depth_passes.py"}
        safe=[dict(file=Path(f.filename).name,line=f.lineno,function=f.name if re.fullmatch(r"[A-Za-z_]\w*",f.name) else "expression") for f in traceback.extract_tb(e.__traceback__) if Path(f.filename).name in names]
        print("GT_P05_TOP_VARYING_UNITY_VERIFY_RETRY_FRAMES "+json.dumps(safe[-12:],sort_keys=True,separators=(",",":")))
        raise SystemExit(2)
if __name__=="__main__":main()
