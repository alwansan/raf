#!/usr/bin/env python3
"""Original stage bodies, native keyword candidate vs identical explicit body control.
Keep projected orphan pairs separate from exact original pairs. Never install.
"""
import argparse,contextlib,json,re,shutil,subprocess,tempfile,traceback
from pathlib import Path
from unittest.mock import patch
from scripts import gt_p05_top_weighted_residual_named_routes as named
from scripts import gt_p05_top_weighted_residual_unity as old
from scripts import gt_p05_top_weighted_residual_engine_pragma as pragma
from scripts import gt_original_921_shaderlab as sl
from scripts import gt_original_921_keyword_routes as kr
from scripts import gt_verify_921_shader_bundle as bundle
from scripts.gt_original_921_cb_hlsl import rebind_constant_buffers
from scripts.gt_original_921_semantics import restore_vertex_inputs,pin_varying_locations
from scripts.w1_recover_depth_passes import stage_variants
from scripts.w1_recover_graphics_programs import decoded_platforms,records
from scripts.gt_keyword_candidate_plan import mode_of
from tools.gt_top_engine_orphan_routes import audit as orphan
need=named.need
RECEIPT=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-top-weighted-residual-engine-bundle-actual-49087478293.json")
UNITY=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-top-weighted-residual-unity-actual-49083101570.json")
ORPH=Path("clients/GT/sessions/20261129-top-material-engine-context/p05-top-weighted-residual-orphan-projection-actual-49085707588.json")
EDITOR=Path("android-port/Experiments/GT/Editor/P05NativeRoutesProbe.cs")
COUNTS=[16,5,8]
MODES=["ForwardBase","ForwardAdd","Deferred"]
PRAGMAS=["multi_compile_fwdbase","multi_compile_fwdadd","multi_compile_prepassfinal"]
NAMES=["Hidden/GT/P05NativeExplicit","Hidden/GT/P05NativeEngine"]
def previous():
    r=json.loads(RECEIPT.read_text());u=json.loads(UNITY.read_text());o=json.loads(ORPH.read_text())
    q=r["observed"]
    need(r["run"]==49087478293 and r["head"]=="bfce94e510b6d7a2c5ad3103013586912e540011" and r["conclusion"]=="success" and r["cleanup_pass"] and r["independent_aggregate_pass"],"bundle_receipt")
    a=[x["both_stages"] for x in q["observations"] if x["arm"]=="engine_tagged"]
    need([x["full_keyword_sets"] for x in a]==[16,13,8] and [x["exact_source_universe_masks"] for x in a]==COUNTS and all(x["paired_missing"]==x["projected_missing"]==x["outside_source_projected"]==0 for x in a),"bundle_scope")
    need(u["run"]==49083101570 and u["conclusion"]=="success" and u["observed"]["vertex_routes_by_pass"]==u["observed"]["fragment_routes_by_pass"]==[8,5,8] and o["run"]==49085707588 and o["observed"]["explicit_candidate_pairs_compiled"]==8 and o["observed"]["one_to_one_eight_fragment_projection"] and not o["observed"]["original_stage_sharing_verified"],"source_scope")
    return u["observed"]
def selector(p,i):return [] if i==0 else ["GT_ORIGINAL_921_P%d_V%d"%(p,i)]
def route_body(private,records,vs,fs,vi,fi):
    rs=[records[vi],records[fi]]
    need(rs[0]["stage"]==1 and rs[1]["stage"]==0,"record_stage")
    for r,v in zip(rs,(vs,fs),strict=True):
        need(r["player_bucket"]==v["player_bucket"] and r["ordinal"]==v["bucket_ordinal"],"record_metadata")
    layouts=sl.paired_uniform_layouts(rs)
    out=[]
    for i,(row,role,index) in enumerate(((vs,"vs",vi),(fs,"fs",fi))):
        code=rebind_constant_buffers((private/f"bound-stage-{index:03d}"/"resource-bound.hlsl").read_text(),layouts[i])
        if i==0:code,_=restore_vertex_inputs(code,(private/row["program_ref"]/"source.dxbc").read_bytes())
        code=sl.unity_varying_semantics(pin_varying_locations(code,1-i))
        code,n=re.subn(r"\bmain(?=\s*\()",f"gt_{role}_main",code);need(n==1,"entry_identity")
        out.append(sl.unity_resource_bindings(code,role))
    return sl.combine_stages(*out)
def block(p,rows,engine):
    keys=[r["keywords"] if engine else selector(p,i) for i,r in enumerate(rows)]
    universe=sorted(set().union(*(set(k) for k in keys)))
    need(len({tuple(k) for k in keys})==len(rows),"route_collision")
    programs={i:r["body"] for i,r in enumerate(rows)}
    clauses=[dict(enabled=k,program=i) for i,k in enumerate(keys)]
    body=kr.routed_stage(clauses,universe,programs)
    need(body.count("#error Unmapped_original_keyword_set")==1,"missing_route_guard")
    pragmas=["#pragma "+PRAGMAS[p]] if engine else ["#pragma multi_compile __ "+" ".join(x for x in universe)]
    if engine and "INSTANCING_ON" in universe:pragmas.append("#pragma multi_compile_instancing")
    return "\n".join(["HLSLPROGRAM","#pragma target 5.0","#pragma vertex gt_vs_main","#pragma fragment gt_fs_main","#pragma use_dxc vulkan",*pragmas,body,"ENDHLSL"])
def compose(private):
    m=json.loads((private/"original-private-variant-manifest.json").read_text())
    parsed=m["original_shader_ParsedForm_full_private"];names=parsed["m_KeywordNames"]
    pairs=m["paired"];orphans=m["unpaired"]
    need(len(pairs)==21 and len(orphans)==8,"source_pair_population")
    rec=json.loads((private/"original-private-parameter-records.json").read_text())["stage_records"]
    need(len(rec)==50,"record_population")
    rows=[[] for _ in COUNTS]
    def add(p,v,f,vi,fi,projected):
        k=sorted(orphan.keywords(v,names))
        need(set(k)<=pragma.PUBLIC and p==rec[vi]["pass"]==rec[fi]["pass"],"public_route")
        rows[p].append(dict(keywords=k,projected=projected,body=route_body(private,rec,v,f,vi,fi)))
    for i,p in enumerate(pairs):
        need(orphan.keywords(p["vs"],names)==orphan.keywords(p["fs"],names),"exact_pair")
        add(p["pass"],p["vs"],p["fs"],2*i,2*i+1,False)
    projected=[]
    for i,o in enumerate(orphans):
        z=orphan.projection(o,pairs,names);p=z["candidate"]
        need(z["kind"]=="unique_one_bit_subset" and p is not None and o["pass"]==p["pass"]==0,"projection")
        j=next(j for j,x in enumerate(pairs) if x is p)
        projected.append(j)
        # Use the FS's own exact binding record; never relabel its source metadata.
        add(0,o["variant"],p["fs"],42+i,2*j+1,True)
    need(len(set(projected))==8 and list(map(len,rows))==COUNTS,"projection_population")
    for rs in rows:rs.sort(key=lambda x:tuple(x["keywords"]))
    layout=(private/"original-private-layout.txt").read_text();parts=layout.split("// Original stage programs attach here")
    need(len(parts)==4,"layout")
    shaders=[];request={"passes":[]}
    for p,rs in enumerate(rows):
        request["passes"].append(dict(index=p,routes=[dict(keywords=r["keywords"],selector=selector(p,i),projected=r["projected"]) for i,r in enumerate(rs)]))
    for arm in (0,1):
        text=parts[0]
        for p,rs in enumerate(rows):text+=block(p,rs,bool(arm))+parts[p+1]
        for mode in MODES:text=text.replace('"LIGHTMODE" = "'+mode.upper()+'"','"LightMode" = "'+mode+'"')
        text,n=re.subn(r'(?m)^Shader "[^"\n]+" \{[ \t]*$','Shader "'+NAMES[arm]+'" {',text,count=1)
        need(n==1 and text.count("#error Unmapped_original_keyword_set")==3 and len(text.encode())<=64*1024*1024,"strict_wrapper")
        sl.verify_entrypoints(text,private,routes=[[r["keywords"] if arm else selector(p,i) for i,r in enumerate(rs)] for p,rs in enumerate(rows)])
        shaders.append(text.encode())
    return shaders,request
def selftest():
    previous()
    rs=[{"keywords":["DIRECTIONAL"],"body":"fixture_a"},{"keywords":["POINT"],"body":"fixture_b"}]
    s=block(1,rs,True);need("#pragma multi_compile_fwdadd\n" in s and "fullshadows" not in s and s.count("#error Unmapped_original_keyword_set")==1 and s.count("fixture_a")==s.count("fixture_b")==1,"guard_control")
    need("GT_ORIGINAL_921_P1_V1" in block(1,rs,False),"selector_control")
    # Exercise the actual route_body path construction with a non-adjacent
    # orphan VS and existing FS, without proprietary inputs or compilers.
    with tempfile.TemporaryDirectory(prefix="gt-native-path-control-") as td:
        private=Path(td)
        for index,marker in ((42,"fixture_vs"),(1,"fixture_fs")):
            folder=private/f"bound-stage-{index:03d}";folder.mkdir()
            (folder/"resource-bound.hlsl").write_text("void main() { /* "+marker+" */ }")
        (private/"fixture-program").mkdir()
        (private/"fixture-program"/"source.dxbc").write_bytes(b"authored_fixture")
        records=[None]*43
        records[42]=dict(stage=1,player_bucket=0,ordinal=2)
        records[1]=dict(stage=0,player_bucket=0,ordinal=1)
        vs=dict(player_bucket=0,bucket_ordinal=2,program_ref="fixture-program")
        fs=dict(player_bucket=0,bucket_ordinal=1)
        with patch.dict(globals(),{"rebind_constant_buffers":lambda source,layout:source,
                "restore_vertex_inputs":lambda source,raw:(source,None),
                "pin_varying_locations":lambda source,stage:source}), \
                patch.object(sl,"paired_uniform_layouts",return_value=[[],[]]), \
                patch.object(sl,"unity_varying_semantics",side_effect=lambda source:source), \
                patch.object(sl,"unity_resource_bindings",side_effect=lambda source,role:source), \
                patch.object(sl,"combine_stages",side_effect=lambda vertex,fragment:vertex+"\n"+fragment):
            out=route_body(private,records,vs,fs,42,1)
            need("gt_vs_main() { /* fixture_vs */ }" in out and "gt_fs_main() { /* fixture_fs */ }" in out,"route_body_path_control")
    print("GT_P05_NATIVE_ROUTES_CONTROLS_PASS")
def stage(a):
    u=previous();pr=old.previous();saved=[]
    orig=named.extend
    def wrap(tree,private,report):
        obs=orig(tree,private,report)
        need(obs["completed_phases"]==list(named.PHASES),"named_recovery")
        need(old.sha((private/"top-weighted-private.shader").read_bytes())==u["source_shader_sha256"],"prior_shader_replay")
        saved.append(compose(private))
        return obs
    with patch.object(named,"extend",side_effect=wrap):q=named.actual(a)
    need(q==pr and len(saved)==1,"named_replay")
    shaders,request=saved[0]
    need(not a.project.exists() and a.project.parent.is_dir(),"project")
    for d in ("Assets/Editor","Packages","ProjectSettings"):(a.project/d).mkdir(parents=True,exist_ok=False)
    for i,s in enumerate(shaders):(a.project/("Assets/GTNative%d.shader"%i)).write_bytes(s)
    raw=json.dumps(request,sort_keys=True,separators=(",",":")).encode();(a.project/"GTNativeRequests.json").write_bytes(raw)
    shutil.copyfile(EDITOR,a.project/"Assets/Editor/P05NativeRoutesProbe.cs")
    (a.project/"Packages/manifest.json").write_text('{"dependencies":{}}\n')
    (a.project/"ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 2021.3.45f2\n")
    return dict(status="STAGED_P05_NATIVE_SOURCE_ROUTE_CANDIDATES",exact_named_replay=True,exact_prior_shader_bytes=True,source_exact_pairs=21,projected_pairs=8,source_stage_slots=50,expected_routes=COUNTS,host_entrypoints_each_arm=58,shader_sha256=[old.sha(s) for s in shaders],request_sha256=old.sha(raw),forwardadd_without_fullshadows=True,unmapped_routes_fail_closed=True,original_stage_sharing_verified=False,production=False,game=False,device=False,XAPK=False)
def decoded_modules(raw,decoder,tmp):
    result={0:set(),4:set()}
    for module in bundle.unity_vulkan_modules(raw):
        if module[:4]==b"LOMS":
            p=subprocess.run([str(decoder)],input=module,capture_output=True,timeout=15)
            need(p.returncode==0,"smolv");module=p.stdout
        models=bundle.spirv_execution_models(module)
        need(len(models)==1 and models<={0,4},"module_model")
        path=tmp/"module.spv";path.write_bytes(module)
        p=subprocess.run(["spirv-val","--target-env","vulkan1.1",str(path)],capture_output=True,timeout=15)
        need(p.returncode==0,"spirv_validation")
        # Compare actual module bytes after removing only debug metadata.
        out=tmp/"nodebug.spv";out.unlink(missing_ok=True)
        p=subprocess.run(["spirv-opt","--strip-debug",str(path),"-o",str(out)],capture_output=True,timeout=15)
        need(p.returncode==0 and out.is_file(),"spirv_strip")
        result[next(iter(models))].add(old.sha(out.read_bytes()))
    return result
def inspect_arm(blob,arm,request,decoder,tmp):
    import UnityPy
    trees=[o.read_typetree() for o in UnityPy.load(blob).objects if o.type.name=="Shader"]
    ts=[t for t in trees if t["m_ParsedForm"]["m_Name"]==NAMES[arm]]
    need(len(ts)==1 and list(ts[0]["platforms"])==[18],"shader_platform")
    t=ts[0];parsed=t["m_ParsedForm"];names=parsed["m_KeywordNames"]
    need(len(names)==len(set(names)) and len(names)<=256,"keyword_table")
    subs=parsed["m_SubShaders"];need(len(subs)==1 and len(subs[0]["m_Passes"])==3,"pass_count")
    [(plat,segments)]=list(decoded_platforms(t));need(plat==18,"platform")
    entries=records(segments);cache={};observations=[];by={}
    for p,(row,pass_) in enumerate(zip(request["passes"],subs[0]["m_Passes"],strict=True)):
        need(mode_of(pass_["m_State"])==MODES[p] and pass_["m_Type"]==0,"pass_state")
        keys={frozenset(r["keywords"] if arm else r["selector"]):i for i,r in enumerate(row["routes"])}
        vs=stage_variants(pass_["progVertex"]);fs=stage_variants(pass_["progFragment"]);need(bool(vs),"vertex_rows")
        extras=[set(),set()];rows_count=[0,0];missing=[0,0]
        for j,stage in enumerate((vs,fs or vs)):
            model=(0,4)[j];rows_count[j]=len(stage)
            for _,_,v in stage:
                ix=v["m_BlobIndex"];idx=v["m_KeywordIndices"]
                need(type(ix) is int and 0<=ix<len(entries) and type(idx) is list and len(idx)==len(set(idx)) and all(type(i) is int and 0<=i<len(names) for i in idx) and not v.get("m_GlobalKeywordIndices") and not v.get("m_LocalKeywordIndices"),"row_identity")
                key=frozenset(names[i] for i in idx)
                if ix not in cache:cache[ix]=decoded_modules(entries[ix][1],decoder,tmp)
                hashes=cache[ix][model]
                if not hashes:missing[j]+=1;continue
                if key not in keys:extras[j].add(key);continue
                by.setdefault((p,keys[key],model),set()).update(hashes)
        paired=sum((p,i,0) in by and (p,i,4) in by and not r["projected"] for i,r in enumerate(row["routes"]))
        projected=sum((p,i,0) in by and (p,i,4) in by and r["projected"] for i,r in enumerate(row["routes"]))
        observations.append(dict(pass_index=p,paired_both=paired,projected_both=projected,extra_vs=len(extras[0]),extra_fs=len(extras[1]),serialized_rows=rows_count,rows_without_execution_model=missing,combined_fragment_table=not fs))
    return observations,by,len(cache)
def verify(a):
    st=json.loads(a.staged.read_text());need(st["status"]=="STAGED_P05_NATIVE_SOURCE_ROUTE_CANDIDATES" and st["expected_routes"]==COUNTS,"stage_receipt")
    raw=(a.project/"GTNativeRequests.json").read_bytes();need(old.sha(raw)==st["request_sha256"],"request_sha")
    req=json.loads(raw)
    u=json.loads((a.project/"ProbeResults/gt-native-editor.json").read_text())
    need(u["unityVersion"]=="2021.3.45f2" and u["androidVulkanOnly"] and u["requestSha256"]==st["request_sha256"] and len(u["arms"])==2 and not u["variantCollectionCreated"],"editor_receipt")
    arm_reports=[];maps=[]
    with tempfile.TemporaryDirectory(prefix="gt-native-decode-",dir=a.out.parent) as td:
        for arm,r in enumerate(u["arms"]):
            need(r["arm"]==arm and r["shaderSha256"]==st["shader_sha256"][arm],"shader_sha")
            if not r["compiled"]:
                arm_reports.append(dict(arm=arm,compiled=False,errors=r["errors"],checkpoint=r["checkpoint"] if r["checkpoint"] in ("import","build","check") else "unknown"));maps.append({});continue
            path=a.project/("ProbeResults/Private%d/gt-native%d"%(arm,arm));data=path.read_bytes()
            need(0<len(data)<=256*1024*1024 and old.sha(data)==r["bundleSha256"] and r["errors"]==0,"bundle_sha")
            rows,by,n=inspect_arm(data,arm,req,a.decoder,Path(td));maps.append(by)
            arm_reports.append(dict(arm=arm,compiled=True,errors=0,passes=rows,decoded_blobs=n,bundle_sha256=r["bundleSha256"]))
    common=set(maps[0])&set(maps[1])
    exact=sum(maps[0][k]==maps[1][k] for k in common)
    return dict(status="OBSERVED_P05_NATIVE_SOURCE_ROUTE_CANDIDATES",arms=arm_reports,common_route_stage_entries=len(common),equal_debug_stripped_module_sets=exact,different_debug_stripped_module_sets=len(common)-exact,
        both_full_exact=all(x["compiled"] and [r["paired_both"]+r["projected_both"] for r in x["passes"]]==COUNTS and all(r["extra_vs"]==r["extra_fs"]==0 and r["rows_without_execution_model"]==[0,0] for r in x["passes"]) for x in arm_reports),source_stage=st,original_stage_sharing_verified=False,original_runtime_keyword_mapping_verified=False,production=False,game=False,device=False,XAPK=False)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("checkout","work","project","out","staged","decoder"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.mode=="selftest":selftest();return
    try:
        need(a.out.is_absolute() and a.project.is_absolute() and not a.out.exists(),"paths")
        with (a.out.parent/("gt-p05-native-"+a.mode+"-private.log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):q=stage(a) if a.mode=="stage" else verify(a)
        named.write_json(a.out,q)
        print("GT_P05_NATIVE_SAFE "+json.dumps(q,sort_keys=True,separators=(",",":")))
    except Exception as e:
        allowed={"bundle_receipt","bundle_scope","source_scope","record_stage","record_metadata","entry_identity","route_collision","missing_route_guard","source_pair_population","record_population","public_route","exact_pair","projection","projection_population","layout","strict_wrapper","named_recovery","prior_shader_replay","named_replay","project","stage_receipt","request_sha","editor_receipt","shader_sha","bundle_sha","shader_platform","keyword_table","pass_count","platform","pass_state","vertex_rows","row_identity","smolv","module_model","spirv_validation","spirv_strip","paths"}
        # Expose only a bounded static callsite, never private paths, data or traceback text.
        safe_functions={"main","stage","wrap","compose","add","route_body","block","verify","inspect_arm","decoded_modules"}
        frames=[f for f in traceback.extract_tb(e.__traceback__) if Path(f.filename).name==Path(__file__).name and f.name in safe_functions]
        location=(frames[-1].name+":"+str(frames[-1].lineno)) if frames else "unknown"
        print("GT_P05_NATIVE_BLOCKED phase="+a.mode+" type="+type(e).__name__+" code="+(str(e) if str(e) in allowed else "unclassified")+" callsite="+location);raise SystemExit(2)
if __name__=="__main__":main()
