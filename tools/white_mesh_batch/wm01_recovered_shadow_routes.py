"""Source-bound 48 exact shadow pairs with genuine program bodies.
Two isolated shaders; retain original pass properties, LOD and render state.
No full shader/subshader, original renderer, runtime route or repair claim.
"""
import argparse,contextlib,itertools,json,re,subprocess,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from tools.white_mesh_batch import wm01_shadow_keyword_declarations as prior
from tools.white_mesh_batch import wm01_direct_multi_keyword_domains as domain
from tools.white_mesh_batch import wm01_direct_multi_parameters as param
from tools.white_mesh_batch import wm01_direct_multi_pair_compose as compose
from tools.white_mesh_batch import wm01_direct_multi_unity_sample as sample
from tools.white_mesh_batch import wm01_direct_multi_unity_material_routes as materials
from tools.white_mesh_batch import wm01_direct_multi_pinned_varyings as pinned
P=prior.P;PROJECT=prior.PROJECT
need=prior.need;sha=prior.sha
def history():
    prior.history();prior.failed_history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47467841490.json").read_text());q=a["observation"];s=a["stage"]
    need(a["run"]==47467841490 and a["job"]==145508966502 and a["head"]=="73791d003b960928baceef669c9d0564ad7ee65d" and a["conclusion"]=="failure" and a["authored_controls"]==8 and a["artifact"]["id"]==15910331970)
    need(s["source_owners_rehashed"] is True and q["status"]=="OBSERVED_SHADOW_KEYWORD_REGISTRATION_DISCRIMINATOR" and q["measurement_complete"] is True and q["authored_control_lanes_exact"]==2)
    for i,r in enumerate(q["rows"]):
        need(r["bundle_built"] is True and r["compiler_errors"]==r["editor_keyword_scope_mismatches"]==r["editor_keyword_space_missing"]==0 and r["registered"]==[0,32,32,0,16,16,2,2][i])
        need(r["vertex"]["exact_matches"]==[16,16,32,16,16,16,2,2][i])
    need(all(q["rows"][i]["exact_declaration_metadata"] is True for i in (2,5)) and q["rows"][2]["instanced_material"] is True and q["original_shader_programs_installed"] is False)
def failed_history():
    a=json.loads(Path("clients/WHITE_MESH/actual-47468952443.json").read_text());q=a["observation"];s=a["stage"]
    need(a["run"]==47468952443 and a["job"]==145512571653 and a["head"]=="844833ef2f815173ab49c33c13c9cf3676f74b7e" and a["conclusion"]=="failure" and a["authored_controls"]==4 and a["artifact"]["id"]==15910697068)
    need(s["source_owners_rehashed"] is True and s["shadow_original_programs_translated"]==18 and s["shadow_original_parameter_blobs"]==11 and s["shadow_exact_original_pairs_staged"]==s["shadow_pairs_bound_exact"]==s["shadow_offline_pairs_exact"]==48 and s["shadow_stage_census"]["counts"]["accepted"]==96)
    need(q["measurement_complete"] is True and q["original_shadow_registered"]==48 and q["original_shadow_decoded_stage_pairs"]==0 and q["engine_routes_verified"] is False)
    for i,r in enumerate(q["rows"]):
        need(r["registered"]==r["requested"]==[32,16][i] and r["compiler_errors"]==1 and r["bundle_built"] is False and r["compiler_callback_census"][0]["exact_matches"]==r["requested"])
def routed_program(names,flags,entries):
    keys={k for k,_ in entries};need(len(keys)==len(entries))
    active=sorted(set().union(*keys));decl=[]
    for g,empty,b in prior.groups(keys,flags):
        decl.append("#pragma "+("multi_compile_local" if b==1 else "multi_compile")+" "+("__ " if empty else "")+" ".join(names[i] for i in g))
    lines=["HLSLPROGRAM","#pragma target 5.0","#pragma use_dxc vulkan","#pragma vertex gt_vs_main","#pragma fragment gt_fs_main",*decl]
    for j,(key,code) in enumerate(entries):
        need("gt_vs_main(" in code and "gt_fs_main(" in code and "#pragma" not in code and "ENDHLSL" not in code)
        condition=" && ".join(("" if i in key else "!")+f"defined({names[i]})" for i in active) or "1"
        lines += [("#if " if j==0 else "#elif ")+condition,code]
    lines+=["#else","#error Unmapped_original_shadow_keyword_set","#endif","ENDHLSL"]
    return "\n".join(lines)
def authored_route_body(i):
    # Unique constants avoid identical program bodies; never admitted as source.
    return ("struct WM01ProbeV {float4 p:SV_Position;};\n"
            "WM01ProbeV gt_vs_main(float4 p:POSITION){WM01ProbeV o;o.p=p+float4("+str(i)+".0e-6,0,0,0);return o;}\n"
            "float4 gt_fs_main(WM01ProbeV i):SV_Target{return float4("+str(i)+".0/64.0,0.25,0.5,1);}")
def capture(parsed,table,distinct,routes,root,measurements,out,*,isolation_hook=None):
    from scripts.w1_recover_graphics_programs import translate
    from scripts.a12_shader_parameter_decode import parse_parameter_blob
    from scripts.t3_spirv_interface_name_drift import read_reflection
    need(not P.exists());P.mkdir(mode=0o700)
    passes=[p for sub in parsed["m_SubShaders"] for p in sub["m_Passes"]]
    names=parsed["m_KeywordNames"];flags=parsed["m_KeywordFlags"]
    selected=[];tasks=[];indices=set();identities=set()
    for pi in (2,6):
        v,f,p,ov,of=routes[pi]
        need(not ov and not of and len(p)==(32 if pi==2 else 16) and measurements[pi]["light_mode"]=="ShadowCaster")
        for k in sorted(p,key=repr):
            vn=len(tasks)
            for stage,r in ((1,v[k]),(0,f[k])):
                tasks.append((len(tasks),pi,stage,k,r,passes[pi]));indices.add(r["parameter_index"]);identities.add(r["ident"])
            selected.append((pi,frozenset(domain.route.keyword_key(k,len(names))),v[k],f[k],vn,vn+1))
    need(len(tasks)==96 and len(selected)==48 and all(x in distinct for x in identities))
    out["phase"]="shadow_exact_stage_translation";tmp=root/"shadow-exact";tmp.mkdir(mode=0o700);dirs={ident:tmp/f"program-{i:03d}" for i,ident in enumerate(sorted(identities))}
    with ThreadPoolExecutor(max_workers=4) as pool:
        translated=list(pool.map(lambda ident:domain.programs.translate_one((ident,distinct[ident]),dirs[ident],translate),sorted(identities)))
    need(all(all(flags) for _,flags in translated) and len(translated)==len(dirs))
    out.update(shadow_original_programs_translated=len(dirs),shadow_original_parameter_blobs=len(indices),phase="shadow_named_stage_binding")
    layouts={}
    for i in sorted(indices):
        x={};parse_parameter_blob(table[i][1],private_layout=x);layouts[i]=x
    bound=tmp/"bound";bound.mkdir(mode=0o700)
    with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(lambda t:param.stage_result(t,layouts,dirs,bound),tasks))
    out["shadow_stage_census"]=param.tally(results,("parameter_decoded","resource_binding_exact","named_cb_offsets_exact","vertex_semantics_exact","accepted"))
    need(len(results)==96 and all(r["accepted"] for r in results))
    pair_tasks=[(pi,v,f,results[vn],results[fn]) for pi,k,v,f,vn,fn in selected]
    with ThreadPoolExecutor(max_workers=4) as pool:
        check=list(pool.map(lambda t:param.pair_result(t[1],t[2],t[3],t[4],dirs,bound),pair_tasks))
    need(all(r["accepted"] for r in check));out["shadow_pairs_bound_exact"]=len(check)
    out["phase"]="shadow_exact_pair_compose";composed=tmp/"composed";composed.mkdir(mode=0o700)
    with ThreadPoolExecutor(max_workers=4) as pool:
        rr=list(pool.map(lambda x:compose.combined_pair(x,dirs,bound,composed,pinned_varyings=True,stage_guard_probe=isolation_hook is not None),enumerate(pair_tasks)))
    out["shadow_offline_pair_census"]=compose.summarize(rr)
    need(all(pinned.exact_interstage(r) and all(r[k] for k in ("vertex_io_locations_exact","fragment_io_locations_exact","vertex_resource_names_types_exact","fragment_resource_names_types_exact")) for r in rr))
    if isolation_hook is not None:
        isolation_hook(parsed,selected,composed,out)
        return
    lanes=[]
    for pi in (2,6):
        entries=[];variants=[];active=set()
        for i,(p,k,*_) in enumerate(selected):
            if p!=pi:continue
            folder=composed/f"pair-{i:04d}";code=(folder/"combined.hlsl").read_text();entries.append((k,code));active.update(k)
            modules={str(model):sample.signature(read_reflection(folder/(suffix+".spv"))) for model,suffix in ((0,"vert"),(4,"frag"))}
            variants.append(dict(keywords=sorted(names[j] for j in k),modules=modules))
        program=routed_program(names,flags,entries)
        i=len(lanes);raw,name,snapshot=materials.single_shader(parsed,pi,i,program)
        (P/f"probe{i}.shader").write_bytes(raw)
        lanes.append(dict(ordinal=i,source_pass=pi,name=name,sha256=sha(raw),shadow=True,mode="recovered_shadow",instanced=True,keywords=[dict(name=names[j],flag=flags[j]) for j in sorted(active)],variants=variants,expected=snapshot))
        # Same source pass layout, exact declarations and complete guard; only
        # replace programs in this separate authored control lane. 
        control_entries=[(k,authored_route_body(j+1)) for j,(k,_) in enumerate(entries)]
        ci=i+2;control_program=routed_program(names,flags,control_entries)
        cr,cn,cs=materials.single_shader(parsed,pi,ci,control_program)
        (P/f"probe{ci}.shader").write_bytes(cr)
        (P/f"control{ci}.json").write_text(json.dumps(dict(ordinal=ci,source_pass=pi,name=cn,sha256=sha(cr),shadow=True,mode="authored_router_control",instanced=True,keywords=[dict(name=names[j],flag=flags[j]) for j in sorted(active)],variants=[dict(keywords=sorted(names[j] for j in k)) for k,_ in control_entries],expected=cs),sort_keys=True)+"\n")
    lanes.extend(json.loads((P/f"control{i}.json").read_text()) for i in (2,3))
    need(len(lanes)==4 and [len(x["variants"]) for x in lanes]==[32,16,32,16])
    (P/"input.json").write_text(json.dumps(dict(lanes=lanes),sort_keys=True)+"\n")
    out.update(shadow_router_controls_staged=2,shadow_source_program_packet_ready=True,shadow_exact_original_pairs_staged=48,shadow_pass_counts=[32,16],shadow_offline_pairs_exact=48,shadow_runtime_route_verified=False)
def stage(manifest,out,run):
    history();failed_history();need(re.fullmatch(r"[0-9]+-[0-9]+",run) is not None and not PROJECT.exists())
    a=SimpleNamespace(manifest=manifest,out=out,multi_probe=True,multi_unity_sample_run_id=None,multi_pinned_varyings=False,multi_pair_compose=False,multi_layout_fog_probe=False,multi_layout_import_run_id=None,multi_layout_repair=False,multi_state_layout=False,multi_route_layout=False,multi_parameters=False,multi_programs=False,multi_payload=False,multi_draw_inputs=False,binding_bundle=False,mesh_bundle=False,material_bundle=False,native_bundle=False,shader_bundle_run_id=None,shader_probe=False,texture_probe=False,vertex_probe=False)
    o=dict(status="INCONCLUSIVE",phase="start",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            domain.direct.run(a,o,multi_geometry_hook=lambda *args:domain.observe(*args,program_hook=capture))
            need(o["source_owners_rehashed"] is True and o["shadow_exact_original_pairs_staged"]==48)
            packet=P/"input.json";d=json.loads(packet.read_text());d["run_id"]=run;packet.write_text(json.dumps(d,sort_keys=True)+"\n")
            o["status"]="PREPARED_ORIGINAL_SHADOW_PROGRAM_ROUTES"
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="multi_keyword_domain_contract" if str(e)=="multi_keyword_domain_contract" else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SHADOW_PROGRAM_STAGE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="PREPARED_ORIGINAL_SHADOW_PROGRAM_ROUTES" else 2
def lookup(table,names,entries):
    result={}
    for _,_,r in table:
        ids=r.get("m_KeywordIndices");ix=r.get("m_BlobIndex")
        need(not any(r.get(k) for k in ("m_GlobalKeywordIndices","m_LocalKeywordIndices")) and type(ids) is list and len(ids)==len(set(ids)) and all(type(i) is int and 0<=i<len(names) for i in ids) and type(ix) is int and 0<=ix<len(entries))
        result.setdefault(frozenset(names[i] for i in ids),set()).add(ix)
    return result
def decode(indices,entries,decoder,tmp,cache):
    from scripts.gt_verify_921_shader_bundle import unity_vulkan_modules,spirv_execution_models
    from scripts.w1_recover_graphics_programs import command
    from scripts.t3_spirv_interface_name_drift import read_reflection
    result={"0":{},"4":{}}
    for ix in sorted(indices):
        if ix not in cache:
            records=[]
            for raw in unity_vulkan_modules(entries[ix][1]):
                if raw[:4]==b"LOMS":
                    r=subprocess.run([str(decoder)],input=raw,capture_output=True,timeout=15);need(r.returncode==0);raw=r.stdout
                digest=sha(raw);path=tmp/(digest+".spv");path.write_bytes(raw)
                need(command(["spirv-val","--target-env","vulkan1.1",str(path)]))
                model=spirv_execution_models(raw);need(model in ({0},{4}))
                records.append((str(next(iter(model))),digest,sample.signature(read_reflection(path))))
            need(bool(records));cache[ix]=records
        for model,digest,sig in cache[ix]:result[model][digest]=sig
    return {k:list(v.values()) for k,v in result.items()}
ERROR_TERMS=("unmapped_original_shadow_keyword_set","undeclared identifier","redefinition","already defined","no matching","cannot convert","cannot map","invalid semantic","duplicate","unsupported","unexpected token","syntax error","unrecognized","out of bounds","overlapping","failed to compile","packoffset","constant buffer","cbuffer","overlap","not supported","not allowed","invalid","expected","missing","unimplemented","conflict","sampler","resource","register","binding","spirv","vk::location","internal error","preprocessor","entry point","error directive","not implemented","unroll")
PLATFORMS={"vulkan","d3d11","d3d12","gles3","gles","metal","glcore","unknown"}
def diagnostic(messages,source):
    lines=source.splitlines();rows=[]
    for r in messages:
        msg=(r.get("message") or "").casefold();details=(r.get("details") or "").casefold();line=r.get("line",0)
        text=msg+" "+details
        categories=[term for term in ERROR_TERMS if term in text]
        platform=(r.get("platform") or "").casefold()
        kind="outside_source"
        if type(line) is int and 1<=line<=len(lines):
            code=lines[line-1].strip()
            kind="unmapped_guard" if code.startswith("#error") else "keyword_condition" if code.startswith(("#if","#elif","#else","#endif")) else "pragma" if code.startswith("#pragma") else "program_or_layout"
        rows.append(dict(categories=categories or ["other"],platform=platform if platform in PLATFORMS else "other",line=line if type(line) is int and 0<=line<=200000 else None,line_category=kind))
    return rows
def verify(stage_path,out,run,decoder):
    o=dict(status="INCONCLUSIVE",phase="verify",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False,authored_shader_bodies=False,full_original_shader_recovered=False,engine_routes_verified=False,original_material_binding_verified=False,original_renderer_draw_verified=False)
    try:
        import UnityPy
        from tools.white_mesh_batch.d_android_native_bundle import serialized_container
        from scripts.w1_recover_graphics_programs import decoded_platforms,records
        from scripts.w1_recover_depth_passes import stage_variants
        s=json.loads(stage_path.read_text());need(s["status"]=="PREPARED_ORIGINAL_SHADOW_PROGRAM_ROUTES" and s["source_owners_rehashed"] is True and s["shadow_exact_original_pairs_staged"]==48)
        pkt=json.loads((P/"input.json").read_text());need(pkt["run_id"]==run and len(pkt["lanes"])==4)
        need((P/"editor-output-private").read_text().strip()==run and (P/"editor-exit-code").read_text().strip()=="0")
        r=json.loads((P/"build.json").read_text());need(r["run_id"]==run and r["unity_version"]=="2021.3.45f2" and r["vulkan_only"] is True and len(r["rows"])==4 and r["input_sha256"]==sha((P/"input.json").read_bytes()))
        rows=[];o["rows"]=rows
        for i,(x,b) in enumerate(zip(pkt["lanes"],r["rows"],strict=True)):
            need(x["ordinal"]==b["ordinal"]==i and b["requested"]==len(x["variants"])==[32,16,32,16][i] and x["sha256"]==sha((P/f"probe{i}.shader").read_bytes()))
            row=dict(ordinal=i,source_pass=x["source_pass"],authored_control=i>=2,requested=b["requested"],registered=b["registered"],registration_rejected=b["rejected"],compiler_errors=b["compiler_errors"],bundle_built=b["built"],phase=b["phase"]);rows.append(row)
            row["registration_error_categories"]=dict(Counter(prior.reason(m) for m in b.get("registration_errors") or []))
            row["compiler_callback_census"]=prior.compiler_census(x,b.get("compiler_rows") or [])
            row["compiler_diagnostics"]=diagnostic(b.get("compiler_messages") or [],(P/f"probe{i}.shader").read_text())
            row["prebuild_diagnostics"]=diagnostic(b.get("prebuild_messages") or [],(P/f"probe{i}.shader").read_text())
            row["compiler_messages_truncated"]=b.get("compiler_messages_truncated") is True
            row["failure_category"]=b.get("failure_category") if b.get("failure_category") in ("InvalidOperationException","ArgumentException","Exception","IOException") else "none_or_other"
            if not b["built"]:continue
            data=(P/f"bundle{i}"/"wm01-keyword-probe").read_bytes();need(0<len(data)<=128*1024**2 and sha(data)==b["bundle_sha256"])
            env=UnityPy.load(data);owners=[z for z in env.objects if z.type.name=="AssetBundle"];need(len(owners)==1)
            audit={};assets=serialized_container(owners[0],owners[0].read_typetree(),{"wm01_keyword_shader":"Shader","wm01_keyword_variants":"ShaderVariantCollection","wm01_keyword_material":"Material"},audit)
            t=assets["wm01_keyword_shader"].read_typetree();parsed=t["m_ParsedForm"];need(parsed["m_Name"]==x["name"] and list(t["platforms"])==[18])
            names=parsed["m_KeywordNames"];flags=dict(zip(names,parsed["m_KeywordFlags"],strict=True))
            passes=[p for sub in parsed["m_SubShaders"] for p in sub["m_Passes"]];need(len(passes)==1)
            row["property_count_exact"]=len(parsed["m_PropInfo"]["m_Props"])==27
            row["lod_exact"]=len(parsed["m_SubShaders"])==1 and parsed["m_SubShaders"][0]["m_LOD"]==x["expected"]["lod"]
            (platform,segments),=list(decoded_platforms(t));entries=records(segments);need(platform==18)
            v=lookup(stage_variants(passes[0]["progVertex"]),names,entries);f=lookup(stage_variants(passes[0]["progFragment"]),names,entries)
            if not f:f=v
            row["vertex_keys"]=prior.compare(x,set(v),flags);row["fragment_keys"]=prior.compare(x,set(f),flags)
            if i>=2:continue
            tmp=P/f"decoded{i}";tmp.mkdir(mode=0o700);cache={};counts=Counter()
            for y in x["variants"]:
                k=frozenset(y["keywords"])
                if k not in v or k not in f:counts["missing_key"]+=1;continue
                try:
                    actual=decode(v[k]|f[k],entries,decoder,tmp,cache)
                    if not actual["0"] or not actual["4"]:counts["missing_stage"]+=1;continue
                    c=sample.compare_modules(y["modules"],actual)
                    counts["both_stages_valid"]+=1
                    for field,val in c.items():
                        if val is True:counts[field]+=1
                    if all(c[z] for z in ("vertex_inputs_exact","vertex_outputs_exact","fragment_inputs_exact","fragment_outputs_exact","interstage_compatible")):counts["all_io_exact"]+=1
                    if c["vertex_resource_names_types_exact"] and c["fragment_resource_names_types_exact"]:counts["direct_resource_names_types_exact"]+=1
                except Exception:counts["module_measurement_failure"]+=1
            row["module_census"]=dict(counts)
        o.update(measurement_complete=len(rows)==4,original_shadow_registered=sum(x["registered"] for x in rows[:2]),original_shadow_exact_key_pairs=sum(min(x.get("vertex_keys",{}).get("exact_matches",0),x.get("fragment_keys",{}).get("exact_matches",0)) for x in rows[:2]),original_shadow_decoded_stage_pairs=sum(x.get("module_census",{}).get("both_stages_valid",0) for x in rows[:2]),original_shadow_io_exact=sum(x.get("module_census",{}).get("all_io_exact",0) for x in rows[:2]),authored_guard_control_bundles=sum(x["bundle_built"] for x in rows[2:]),compiler_diagnostics_complete=all(not x["compiler_messages_truncated"] and len(x["compiler_diagnostics"])==x["compiler_errors"] for x in rows))
        need(all(x["bundle_built"] and x["registered"]==x["requested"] and x["compiler_errors"]==0 and x["property_count_exact"] and x["lod_exact"] and all(x[k]["missing"]==x[k]["unexpected"]==x[k]["flag_mismatches"]==x[k]["missing_declared_flags"]==0 for k in ("vertex_keys","fragment_keys")) and x["module_census"].get("all_io_exact",0)==x["requested"] for x in rows[:2]))
        o.update(status="OBSERVED_ORIGINAL_SHADOW_PROGRAM_ROUTE_BUNDLES",phase="complete")
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="multi_keyword_domain_contract" if str(e)=="multi_keyword_domain_contract" else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SHADOW_PROGRAM_VERIFY "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_ORIGINAL_SHADOW_PROGRAM_ROUTE_BUNDLES" else 2
class Controls(unittest.TestCase):
    def test_history(self):history();failed_history()
    def test_router(self):
        body="float4 gt_vs_main(){return 0;} float4 gt_fs_main(){return 0;}"
        r=routed_program(["A"],[1],[(frozenset(),body),(frozenset({0}),body)])
        self.assertIn("#pragma multi_compile_local __ A",r);self.assertIn("#if !defined(A)",r);self.assertIn("#elif defined(A)",r);self.assertIn("#error Unmapped_original_shadow_keyword_set",r);self.assertNotIn("only_renderers",r)
    def test_duplicate_keys(self):
        with self.assertRaises(ValueError):routed_program(["A"],[1],[(frozenset(),""),(frozenset(),"")])
    def test_guard_classification(self):
        q=diagnostic([dict(message="private Unmapped_original_shadow_keyword_set",platform="Vulkan",line=2)],"body\n#error marker")
        self.assertEqual(q,[dict(categories=["unmapped_original_shadow_keyword_set"],platform="vulkan",line=2,line_category="unmapped_guard")])
    def test_private_message(self):
        q=diagnostic([dict(message="unrecognized private identifier",platform="private",line=3)],"one")
        self.assertEqual(q,[dict(categories=["unrecognized"],platform="other",line=3,line_category="outside_source")])
    def test_authored_body(self):
        self.assertNotEqual(authored_route_body(1),authored_route_body(2));self.assertIn("gt_vs_main(",authored_route_body(1))
    def test_lookup(self):
        self.assertEqual(lookup([(0,0,{"m_KeywordIndices":[0],"m_BlobIndex":0})],["A"],[(0,b"x")]),{frozenset({"A"}):{0}})
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"));p.add_argument("--manifest",type=Path);p.add_argument("--stage",type=Path);p.add_argument("--decoder",type=Path);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    return stage(a.manifest,a.out,a.run_id) if a.mode=="stage" else verify(a.stage,a.out,a.run_id,a.decoder)
if __name__=="__main__":raise SystemExit(main())
