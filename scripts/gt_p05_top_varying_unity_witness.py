#!/usr/bin/env python3
"""Unity Android Vulkan A/B of two source-authenticated varying-location edits.
Compile and inspect actual emitted shader modules. No player or pixel claim.
"""
import argparse,contextlib,json,re,subprocess,tempfile
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_varying_pin_witness as witness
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

def stage(a):
    expected=previous();captured=[];compose=native.compose
    def capture(private):
        shaders,req=compose(private)
        m=json.loads((private/"original-private-variant-manifest.json").read_text())
        names=m["original_shader_ParsedForm_full_private"]["m_KeywordNames"];pairs=m["paired"];orphans=m["unpaired"]
        records=json.loads((private/"original-private-parameter-records.json").read_text())["stage_records"]
        need(len(pairs)==21 and len(orphans)==8 and len(records)==50,"population")
        mapping={}
        def add(v,f,vi,fi,projected):
            k=tuple(sorted(native.orphan.keywords(v,names)))
            need(k not in mapping and records[vi]["pass"]==records[fi]["pass"]==0,"route_identity")
            mapping[k]=(v,f,vi,fi,projected)
        for i,p in enumerate(pairs):
            if p["pass"]==0:add(p["vs"],p["fs"],2*i,2*i+1,False)
        for i,o in enumerate(orphans):
            z=native.orphan.projection(o,pairs,names);p=z["candidate"]
            need(z["kind"]=="unique_one_bit_subset" and p is not None and p["pass"]==o["pass"]==0,"projection")
            j=next(j for j,x in enumerate(pairs) if x is p)
            add(o["variant"],p["fs"],42+i,2*j+1,True)
        routes=req["passes"][0]["routes"]
        need(len(mapping)==len(routes)==16 and set(mapping)=={tuple(r["keywords"]) for r in routes},"route_population")
        oldrows=[];newrows=[]
        for i,r in enumerate(routes):
            v,f,vi,fi,projected=mapping[tuple(r["keywords"])]
            need(projected==r["projected"]==expected["rows"][i]["projected"],"route_identity")
            body=native.route_body(private,records,v,f,vi,fi)
            oldrows.append(dict(keywords=r["keywords"],body=body))
            if i in AFFECTED:
                with patch.object(native.sl,"unity_varying_semantics",side_effect=lambda text:text):
                    new=native.route_body(private,records,v,f,vi,fi)
                need(new!=body and native.sl.unity_varying_semantics(new)==body and "[[vk::location" in new,"attribute_only")
            else:new=body
            newrows.append(dict(keywords=r["keywords"],body=new))
        need([i for i,(x,y) in enumerate(zip(oldrows,newrows,strict=True)) if x!=y]==AFFECTED,"delta_scope")
        baseline=shaders[1].decode("utf-8")
        blocks=list(re.finditer(r"(?ms)^HLSLPROGRAM\n.*?^ENDHLSL$",baseline))
        need(len(blocks)==3 and native.block(0,oldrows,True)==blocks[0].group(),"baseline_block")
        newblock=native.block(0,newrows,True)
        need(native.sl.unity_varying_semantics(newblock)==blocks[0].group(),"attribute_only")
        changed=baseline[:blocks[0].start()]+newblock+baseline[blocks[0].end():]
        name=native.NAMES[1];clone=renamed(changed,name,PINNED)
        need(native.sl.unity_varying_semantics(renamed(clone,PINNED,name))==baseline,"exact_reverse")
        captured.append((shaders[1],clone.encode()))
        return shaders,req
    with patch.object(native,"compose",side_effect=capture):q=witness.actual(a)
    need(q==expected and len(captured)==1,"exact_host_witness_replay")
    baseline,clone=captured[0]
    request=(a.project/"GTNativeRequests.json").read_bytes();req=json.loads(request)
    need([len(p["routes"]) for p in req["passes"]]==COUNTS and (a.project/"Assets/GTNative1.shader").read_bytes()==baseline,"source_replay")
    (a.project/"Assets/GTNative0.shader").write_bytes(baseline)
    (a.project/"Assets/GTNative1.shader").write_bytes(clone)
    return dict(status="STAGED_P05_TOP_VARYING_UNITY_WITNESS",prior_pin_run=49181369434,exact_host_witness_replay=True,changed_forwardbase_route_ordinals=AFFECTED,unchanged_forwardbase_routes=14,unchanged_other_pass_routes=13,attribute_only_delta_except_diagnostic_name=True,identical_native_keyword_routes=True,expected_routes=COUNTS,shader_sha256=[sha(baseline),sha(clone)],request_sha256=sha(request),production=False,game=False,device=False,XAPK=False)

def run_tool(args):
    p=subprocess.run(args,capture_output=True,timeout=30)
    need(p.returncode==0,"module_tool")
    return p.stdout

def decode_interfaces(raw,decoder,tmp,interfaces):
    result={0:set(),4:set()}
    for module in native.bundle.unity_vulkan_modules(raw):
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

def verify(a):
    previous();s=json.loads(a.staged.read_text())
    need(s["status"]=="STAGED_P05_TOP_VARYING_UNITY_WITNESS" and s["exact_host_witness_replay"] and s["changed_forwardbase_route_ordinals"]==AFFECTED and s["attribute_only_delta_except_diagnostic_name"] and s["identical_native_keyword_routes"],"stage_receipt")
    raw=(a.project/"GTNativeRequests.json").read_bytes();need(sha(raw)==s["request_sha256"],"request_sha")
    req=json.loads(raw);need([len(p["routes"]) for p in req["passes"]]==COUNTS,"request_scope")
    names=[native.NAMES[1],PINNED];shaders=[(a.project/"Assets/GTNative%d.shader"%i).read_bytes() for i in range(2)]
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
            data=(a.project/"ProbeResults/Private%d/gt-native%d"%(i,i)).read_bytes()
            need(0<len(data)<=256*1024*1024 and sha(data)==r["bundleSha256"] and r["errors"]==0,"bundle_sha")
            interfaces={}
            def decode(raw,decoder,tmp):return decode_interfaces(raw,decoder,tmp,interfaces)
            with patch.object(native,"NAMES",[names[i],names[i]]),patch.object(native,"decoded_modules",side_effect=decode):
                rows,by,_=native.inspect_arm(data,1,req,a.decoder,Path(td))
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
    return dict(status="OBSERVED_P05_TOP_VARYING_UNITY_WITNESS",source_stage=s,unity_version=u["unityVersion"],android_vulkan_only=True,arms=reports,both_full_native_route_population=full,pinned_candidate_compiled=reports[1]["compiled"],baseline_mismatch_route_ordinals=baseline_mismatches,corrected_route_ordinals=repaired,regressed_route_ordinals=regressed,untouched_expected_module_entries=len(untouched),untouched_common_module_entries=len(common),untouched_debug_stripped_module_sets_equal=sum(maps[0][k]==maps[1][k] for k in common),actual_unity_emitted_two_route_type_repair_verified=bool(full and baseline_mismatches==repaired==AFFECTED and not regressed and all(c["all_combinations_complete_type_match"] for c in after)),actual_runtime_route_verified=False,actual_fragment_execution_verified=False,actual_visibility_verified=False,rgb_value_equivalence_verified=False,original_runtime_cause_verified=False,production=False,game=False,device=False,XAPK=False)

def selftest():
    previous();witness.selftest()
    a='\n'.join(['OpEntryPoint Vertex %1 "main" %5','OpDecorate %5 Location 0','%2 = OpTypeFloat 32','%3 = OpTypeVector %2 4','%4 = OpTypePointer Output %3','%5 = OpVariable %4 Output'])
    v=prior.interface(a,"Vertex","Output")
    b=a.replace("Vertex","Fragment").replace("Output","Input")
    f=prior.interface(b,"Fragment","Input");bad=prior.interface(b.replace("Vector %2 4","Vector %2 3"),"Fragment","Input")
    inter={(0,"v"):v,(4,"f"):f,(4,"bad"):bad,(4,"unknown"):None}
    need(pair_summary({"v"},{"f"},inter)["all_combinations_complete_type_match"],"fixture")
    q=pair_summary({"v"},{"f","bad","unknown"},inter)
    need(q["pair_combinations"]==3 and q["type_match_combinations"]==q["type_mismatch_combinations"]==q["unresolved_combinations"]==1 and not q["all_combinations_complete_type_match"],"fixture")
    need(not pair_summary(set(),{"f"},inter)["all_combinations_complete_type_match"],"fixture")
    print("GT_P05_TOP_VARYING_UNITY_WITNESS_CONTROLS_PASS")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.project.is_absolute() and a.out.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-top-varying-unity-witness-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True,indent=2);f.write("\n")
        print("GT_P05_TOP_VARYING_UNITY_WITNESS_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"pin_receipt","pin_scope","shader_identity","population","route_identity","projection","route_population","attribute_only","delta_scope","baseline_block","exact_reverse","exact_host_witness_replay","source_replay","module_tool","smolv","module_extent","module_model","module_strip","interface_parse","pair_budget","pair_partition","stage_receipt","request_sha","request_scope","shader_replay","editor_receipt","shader_sha","bundle_sha","paths"}
        print("GT_P05_TOP_VARYING_UNITY_WITNESS_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified"))
        raise SystemExit(2)
if __name__=="__main__":main()
