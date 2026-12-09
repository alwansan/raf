"""Expanded 692-key private Unity candidate derived from the verified
seven-pass 564-key builder, with 128 exact noncolliding offline witnesses.
Retain original stage pair identities, no fallback, no game admission.
"""
import argparse,copy,functools,json,unittest
from pathlib import Path
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor
from tools.white_mesh_batch import wm01_astc_normal_export_transaction as tx
from tools.white_mesh_batch import wm01_preserved_consumer_compose as prior
from tools.white_mesh_batch import wm01_preserved_consumer_interface as interface
from tools.white_mesh_batch import wm01_preserved_consumer_stage_gap as gap
from tools.white_mesh_batch import wm01_preserved_consumer_keyword_routes as routes
from tools.white_mesh_batch import wm01_integrated_original_routes as integrated
from tools.white_mesh_batch import wm01_multi_keyword_cover as cover
from tools.white_mesh_batch import wm01_direct_multi_keyword_domains as domain
from tools.white_mesh_batch import wm01_preserved_consumer_full_unity as original
from tools.white_mesh_batch import wm01_untested_stage_composition as expansion
from collections import defaultdict

P=integrated.P;need=tx.need;sha=integrated.sha;load=tx.load
param=integrated.param;compose=integrated.compose;pinned=integrated.pinned
adapt=integrated.adapt;repair=integrated.repair;shadow=integrated.shadow
base=integrated.base;forward=integrated.forward;strip=integrated.strip;sample=integrated.sample;layout=integrated.layout
AFFECTED=(0,3,4);COUNTS=[160,156,32,128,80,120,16];ADDED=[80,0,0,48,40,0,0];COVERS=[512,640,32,256,256,320,16]
EXTRA=[64,0,0,32,32,0,0]
BASE_IO=[80,156,4,80,40,120,4]
BASE_STATE=[["gpuProgramID"],["fogColor","gpuProgramID"],["gpuProgramID"],["gpuProgramID"],["gpuProgramID"],["fogColor","gpuProgramID"],["gpuProgramID"]]

def history():
    original.history();expansion.history()
    p=load(Path("clients/WHITE_MESH/actual-48227839870.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==(48227839870,148043901849,"38bf06f0553352e508636a8a790b496d5068a945","success",71,17))
    need(q["status"]==expansion.STATUS and q["source_rehash_gate_passed"] and q["inventory_unchanged"])
    need((q["composition_existing_keys_preserved"],q["composition_unambiguous_novel_keys"],q["composition_exact_pairs"],q["composition_existing_key_collisions"],q["composition_ambiguous_novel_keys"])==(564,128,128,0,0))
    need([x["candidate_keys"] for x in q["composition_catalogs"]]==COUNTS and [x["declaration_cover_keys"] for x in q["composition_catalogs"]]==COVERS)
    p=load(Path("clients/WHITE_MESH/actual-48217644383-attempt2.json"));q=p["full_verify"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"])==(48217644383,148013611456,"2ed2eaa2cfdc3ad8cffca5ee55be4d0f4924b708","success"))
    need(q["status"]=="OBSERVED_FIFTH_FULL_UNITY_IMPORT" and q["candidate_bundle_verified"] and q["decoded_pairs"]==q["source_compatible_pairs"]==q["source_named_graph_exact_pairs"]==564)
    need([r["decoded_pairs"] for r in q["rows"]]==original.COUNTS)
    need([r["original_exact_io_pairs"] for r in q["rows"]]==BASE_IO and [r["state_differing_fields"] for r in q["rows"]]==BASE_STATE)

def pairs_for_pass(v,f,p,saved,count,novel,pi):
    old=[(k,k,False) for k in sorted(p,key=repr)]+[(vk,fk,True) for vk,fk in interface.select_witnesses(v,f,p,saved,count)]
    decode=lambda k:frozenset(domain.route.keyword_key(k,count))
    old_keys={decode(vk)|decode(fk):(vk,fk) for vk,fk,_ in old}
    need(len(old_keys)==len(old)==original.COUNTS[pi])
    need(len(novel)==len(set(novel))==EXTRA[pi])
    need(all(vk in v and fk in f and vk!=fk for vk,fk in novel))
    keys,q=expansion.catalog(old_keys,[(decode(vk)|decode(fk),(vk,fk)) for vk,fk in novel])
    need(len(keys)==EXTRA[pi] and q["existing_key_collisions"]==q["ambiguous_novel_keys"]==q["existing_identical_pairs"]==0)
    entries=old+[(vk,fk,True) for vk,fk in sorted(novel)]
    need(len({decode(vk)|decode(fk) for vk,fk,_ in entries})==len(entries)==COUNTS[pi])
    return entries

def router(names,flags,entries,pi):
    keys=[k for k,_ in entries];groups,fixed,superset=cover.plan(keys,flags)
    need(pi in AFFECTED and len(set(keys))==len(keys)==COUNTS[pi] and len(superset)==COVERS[pi])
    need({names[j] for j in fixed}==({"DIRECTIONAL"} if pi in (0,4) else set()))
    active=sorted(set().union(*keys)-fixed)
    need(len({k-fixed for k in keys})==len(keys))
    lines=["HLSLPROGRAM","#pragma target 5.0","#pragma only_renderers vulkan","#pragma use_dxc vulkan","#pragma vertex gt_vs_main","#pragma fragment gt_fs_main"]
    lines.extend("#pragma "+("multi_compile_local" if b==1 else "multi_compile")+" "+("__ " if empty else "")+" ".join(names[j] for j in g) for g,empty,b in groups)
    for j,(k,body) in enumerate(entries):
        cond=" && ".join(("defined(" if x in k else "!defined(")+names[x]+")" for x in active)
        need(bool(cond) and "#pragma" not in body and "ENDHLSL" not in body)
        lines.extend([("#if " if j==0 else "#elif ")+cond,body])
    lines.extend(["#else","#error unmapped_fifth_diagnostic_keyword_set","#endif","ENDHLSL"])
    return "\n".join(lines),fixed,superset,active

def recover(parsed,table,distinct,routes,root,saved,out,witness_plan):
    from scripts.w1_recover_graphics_programs import translate
    from scripts.a12_shader_parameter_decode import parse_parameter_blob
    from scripts.t3_spirv_interface_name_drift import read_reflection
    need(not P.exists());P.mkdir(mode=0o700)
    passes=[p for sub in parsed["m_SubShaders"] for p in sub["m_Passes"]]
    names=parsed["m_KeywordNames"];flags=parsed["m_KeywordFlags"]
    selected=[];tasks=[];indices=set();identities=set()
    for pi in range(7):
        v,f,p,ov,of=routes[pi]
        need(len(p)==cover.COUNTS[pi])
        entries=pairs_for_pass(v,f,p,saved,len(names),witness_plan.get(pi,set()),pi)
        for vk,k,is_new in entries:
            vn=len(tasks)
            for stage,r in ((1,v[vk]),(0,f[k])):
                tasks.append((len(tasks),pi,stage,vk if stage==1 else k,r,passes[pi]));indices.add(r["parameter_index"]);identities.add(r["ident"])
            selected.append((pi,frozenset(domain.route.keyword_key(vk,len(names)))|frozenset(domain.route.keyword_key(k,len(names))),v[vk],f[k],vn,vn+1,is_new))
    need(len(tasks)==1384 and len(selected)==692 and sum(x[-1] for x in selected)==168 and all(x in distinct for x in identities))
    out["phase"]="integrated_exact_stage_translation";tmp=root/"integrated-exact";tmp.mkdir(mode=0o700);dirs={ident:tmp/f"program-{i:03d}" for i,ident in enumerate(sorted(identities))}
    with ThreadPoolExecutor(max_workers=4) as pool:
        translated=list(pool.map(lambda ident:domain.programs.translate_one((ident,distinct[ident]),dirs[ident],translate),sorted(identities)))
    need(all(all(flags) for _,flags in translated) and len(translated)==len(dirs))
    out.update(integrated_original_programs_translated=len(dirs),integrated_original_parameter_blobs=len(indices),phase="integrated_named_stage_binding")
    layouts={}
    for i in sorted(indices):
        x={};parse_parameter_blob(table[i][1],private_layout=x);layouts[i]=x
    bound=tmp/"bound";bound.mkdir(mode=0o700)
    with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(lambda t:param.stage_result(t,layouts,dirs,bound),tasks))
    out["integrated_stage_census"]=param.tally(results,("parameter_decoded","resource_binding_exact","named_cb_offsets_exact","vertex_semantics_exact","accepted"))
    need(len(results)==1384 and all(r["accepted"] for r in results))
    pair_tasks=[(pi,v,f,results[vn],results[fn]) for pi,k,v,f,vn,fn,is_new in selected]
    with ThreadPoolExecutor(max_workers=4) as pool:
        check=list(pool.map(lambda t:param.pair_result(t[1],t[2],t[3],t[4],dirs,bound),pair_tasks))
    need(all(r["accepted"] for r in check));out["integrated_pairs_bound_exact"]=len(check)
    out["phase"]="integrated_exact_pair_compose";composed=tmp/"composed";composed.mkdir(mode=0o700)
    with ThreadPoolExecutor(max_workers=4) as pool:
        rr=list(pool.map(lambda x:compose.combined_pair(x,dirs,bound,composed,pinned_varyings=True,stage_guard_probe=True),enumerate(pair_tasks)))
    out["integrated_offline_pair_census"]=compose.summarize(rr)
    need(all(pinned.exact_interstage(r) and all(r[k] for k in ("vertex_io_locations_exact","fragment_io_locations_exact","vertex_resource_names_types_exact","fragment_resource_names_types_exact")) for r in rr))
    return selected,composed
def prepare(parsed,table,distinct,rows,saved,out,witness_plan):
    from scripts.w1_depth_shaderlab import tags,render_state
    import tempfile
    with tempfile.TemporaryDirectory(prefix="wm01-fifth-unity-") as tmp:
        selected,composed=recover(parsed,table,distinct,rows,Path(tmp),saved,out,witness_plan)
        bodies=integrated.shadow_bodies(selected,composed,out)
        names=parsed["m_KeywordNames"];flags=parsed["m_KeywordFlags"];props=parsed["m_PropInfo"]["m_Props"];need(len(props)==27)
        name="Hidden/WM01/Expanded692Diagnostic"
        lines=[f'Shader "{name}" {{',"Properties {",*[repair.serialize_row(parsed,p) for p in props],"}"]
        lanes=[];subshaders=[];pi=-1
        for si,sub in enumerate(parsed["m_SubShaders"]):
            lines.extend(["SubShader {","LOD "+str(sub["m_LOD"]),tags(sub["m_Tags"])])
            count=0
            for p in sub["m_Passes"]:
                pi+=1
                i=len(lanes);entries=[];variants=[]
                subset=[(j,k,z[-1]) for j,z in enumerate(selected) for k in [z[1]] if z[0]==pi]
                for j,k,is_new in subset:
                    folder=composed/f"pair-{j:04d}"
                    entries.append((k,bodies[j] if pi in (2,6) else (folder/"combined.hlsl").read_text()))
                    variants.append((k,is_new,{str(model):adapt.signature(folder/(suffix+".spv")) for model,suffix in ((0,"vert"),(4,"frag"))}))
                if pi in AFFECTED:
                    program,fixed,superset,active=router(names,flags,entries,pi)
                else:
                    keys=[k for k,_ in entries];groups,fixed,superset=cover.plan(keys,flags);active=set().union(*keys)-fixed
                    need(len(keys)==COUNTS[pi] and len(superset)==COVERS[pi])
                    program=shadow.default_router(names,flags,entries) if pi in (2,6) else integrated.remaining.program(names,flags,entries)
                state=copy.deepcopy(p["m_State"]);need(state["m_LOD"]==sub["m_LOD"]);pass_name=f"WM01_PASS_{i}";state["m_Name"]=pass_name;state["m_LOD"]=0
                lines.extend(["Pass {",render_state(state,allow_selective_color_mask=True),program,"}"])
                lanes.append(dict(ordinal=i,source_pass=pi,mode=cover.MODES[pi],pass_name=pass_name,subshader=si,local_pass=count,expected_state=copy.deepcopy(p["m_State"]),expected_type=p["m_Type"],expected_lod=sub["m_LOD"],fixed_names=sorted(names[j] for j in fixed),keywords=[dict(name=names[j],flag=flags[j]) for j in active],variants=[dict(keywords=sorted(names[j] for j in k-fixed),diagnostic_addition=is_new,modules=modules) for k,is_new,modules in variants],candidate_keys=[dict(keywords=sorted(names[j] for j in k-fixed)) for k in superset],compiler="default" if pi in (2,6) else "dxc"))
                count+=1
            subshaders.append(dict(lod=sub["m_LOD"],tags=sub["m_Tags"],count=count));lines.append("}")
        lines.append("}");raw=("\n".join(lines)+"\n").encode()
        need(0<len(raw)<=128*1024**2 and [s["count"] for s in subshaders]==[4,3] and [len(x["variants"]) for x in lanes]==COUNTS and [sum(v["diagnostic_addition"] for v in x["variants"]) for x in lanes]==ADDED)
        controls=[]
        for compiler in ("dxc","default"):
            for kind in ("calibration","shared"):
                data=adapt.cal.authored_shader(compiler) if kind=="calibration" else adapt.shared.source(compiler)
                i=len(controls);n=f"Hidden/WM01/{'BindingCalibration' if kind=='calibration' else 'SharedSampler'}/{compiler}"
                (P/f"control{i}.shader").write_bytes(data);controls.append(dict(ordinal=i,name=n,sha256=sha(data),compiler=compiler,kind=kind))
        (P/"candidate.shader").write_bytes(raw)
        (P/"input.json").write_text(json.dumps(dict(name=name,sha256=sha(raw),lanes=lanes,properties=props,subshaders=subshaders,controls=controls),sort_keys=True)+"\n")
    out.update(full_candidate_keys=692,original_keys=524,additional_witness_keys=168,previous_diagnostic_keys=40,new_diagnostic_keys=128,affected_source_passes=list(AFFECTED),full_pass_counts=COUNTS,declaration_covers=COVERS,full_seven_pass_candidate_verified=False)

def stage(a):
    result=dict(status="INCONCLUSIVE",phase="history_and_source",run_id=a.run_id,production_modified=False,game_runtime=False,physical_phone=False,original_payload_exported=False,XAPK=False,preserved_consumer_admitted_for_repair=False)
    old=tx.identity_plan;captured={};built={}
    gaps=expansion.prior.gaps
    def capture(parsed,table,distinct,matches,hits,details,names,flags,passes,rows,projection,progress):
        plan=defaultdict(set);members=[]
        def collect(pi,mk,vk,fk):
            plan[pi].add((vk,fk));members.append((pi,mk,vk,fk))
        q=gaps.inspect(matches,hits,details,names,flags,passes,rows,projection,progress,witness_hook=collect)
        need(len(members)==160 and len(set(members))==160 and [len(plan.get(pi,())) for pi in range(7)]==EXTRA)
        need(q["gap_both_stages_same_context_witness_available_material_passes"]==15)
        known=details["known_ordered"];need(len(known)==5)
        saved=[frozenset(i for i,n in enumerate(names) if n in known[j][2]) for j in (0,4)]
        progress["phase"]="prepare_expanded_692_key_candidate"
        prepare(parsed,table,distinct,rows,saved,built,plan)
    def hook(cfg,src,chosen):
        base_result=old(cfg,src,chosen)
        captured.update(gaps.census.observe(src,chosen,result,lambda *args:gaps.domain.inspect(*args,program_hook=capture)))
        result["phase"]="inherited_source_rehash";return base_result
    try:
        history();need(not P.exists() and not integrated.base.PROJECT.exists());tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and built.get("full_candidate_keys")==692)
        packet=load(P/"input.json");packet["run_id"]=a.run_id;(P/"input.json").write_text(json.dumps(packet,sort_keys=True)+"\n")
        result.update(built,status="PREPARED_WM01_EXPANDED_692_UNITY_IMPORT",phase="complete",source_rehash_gate_passed=True)
    except Exception as e:result.update(built,failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(result,sort_keys=True)+"\n");print("WM01_EXPANDED_692_UNITY_STAGE "+json.dumps(result,sort_keys=True))
    return 0 if result["status"]=="PREPARED_WM01_EXPANDED_692_UNITY_IMPORT" else 2

def tables_by_key(p,names,entries,expected_count):
    from scripts.b25_foam_cb_namebridge import original_name_registry
    from scripts.w1_recover_depth_passes import stage_variants
    from scripts.a12_shader_parameter_decode import parse_parameter_blob
    prog=p["progFragment"];rows=stage_variants(prog)
    if not rows:prog=p["progVertex"];rows=stage_variants(prog)
    registry=original_name_registry(p["m_NameIndices"]);indices=prog.get("m_ParameterBlobIndices",[]);result={}
    need(expected_count in (80,128,160) and expected_count<=len(rows)<=6*expected_count)
    for bucket,ordinal,row in rows:
        overrides=[]
        if bucket is not None and indices:
            ix=indices[bucket][ordinal];need(type(ix) is int and 0<=ix<len(entries))
            d={};parse_parameter_blob(entries[ix][1],private_layout=d);overrides=d["resources"]
        elif row.get("m_Parameters"):raise ValueError("inline_parameter_schema")
        k=next(iter(base.lookup([(bucket,ordinal,row)],names,entries)))
        result.setdefault(k,[]).append(adapt.cal.texture_rows(prog["m_CommonParameters"],registry,overrides))
    need(len(result)==expected_count and sum(map(len,result.values()))==len(rows))
    return result

def verify(stage_path,out,run,decoder):
    o=dict(status="INCONCLUSIVE",phase="verify",run_id=run,game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False,authored_shader_bodies=False,original_shader_programs_installed=False,engine_routes_verified=False)
    try:
        import UnityPy
        from tools.white_mesh_batch.d_android_native_bundle import serialized_container
        from scripts.w1_recover_graphics_programs import decoded_platforms,records
        from scripts.w1_recover_depth_passes import stage_variants
        s=json.loads(stage_path.read_text());need(s["status"]=="PREPARED_WM01_EXPANDED_692_UNITY_IMPORT" and s["source_rehash_gate_passed"] is True and s["full_candidate_keys"]==692 and s["original_keys"]==524 and s["additional_witness_keys"]==168 and s["previous_diagnostic_keys"]==40 and s["new_diagnostic_keys"]==128)
        packet=json.loads((P/"input.json").read_text());need(packet["run_id"]==run and len(packet["lanes"])==7 and sha((P/"candidate.shader").read_bytes())==packet["sha256"])
        need((P/"editor-output-private").read_text().strip()==run and (P/"editor-exit-code").read_text().strip()=="0")
        r=json.loads((P/"build.json").read_text());need(r["run_id"]==run and r["unity_version"]=="2021.3.45f2" and r["vulkan_only"] is True and r["input_sha256"]==sha((P/"input.json").read_bytes()))
        o.update(editor_phase=r["phase"],editor_failure_category=r.get("failure_category") if r.get("failure_category") in {"InvalidOperationException","ArgumentException","UnityException","IOException"} else None,registered=r["registered"],rejected=r["rejected"],requested=r["requested"],compiler_errors=r["compiler_errors"],bundle_built=r["built"],svc_used=False)
        rows=[];o["rows"]=rows
        o["control_builds"]=[dict(ordinal=i,built=b["built"],compiler_errors=b["compiler_errors"]) for i,b in enumerate(r["controls"])]
        callbacks=r.get("compiler_rows") or []
        need(all(type(x["ordinal"]) is int and 0<=x["ordinal"]<7 for x in callbacks))
        for i,x in enumerate(packet["lanes"]):rows.append(dict(ordinal=i,mode=x["mode"],compiler_callbacks=strip.census(x,[a for a in callbacks if a["ordinal"]==i])))
        need(r["built"] is True and r["compiler_errors"]==0)
        data=(P/"bundle"/"wm01-integrated-original").read_bytes();need(0<len(data)<=128*1024**2 and sha(data)==r["bundle_sha256"])
        env=UnityPy.load(data);owners=[z for z in env.objects if z.type.name=="AssetBundle"];need(len(owners)==1)
        assets=serialized_container(owners[0],owners[0].read_typetree(),{"wm01_integrated_shader":"Shader","wm01_integrated_material":"Material"},o)
        tree=assets["wm01_integrated_shader"].read_typetree();z=tree["m_ParsedForm"];need(z["m_Name"]==packet["name"] and list(tree["platforms"])==[18])
        (platform,segments),=list(decoded_platforms(tree));need(platform==18);entries=records(segments)
        names=z["m_KeywordNames"];flags=dict(zip(names,z["m_KeywordFlags"],strict=True))
        o["properties_exact"]=layout.packed(z["m_PropInfo"]["m_Props"])==layout.packed(packet["properties"])
        o["subshader_topology_exact"]=[len(a["m_Passes"]) for a in z["m_SubShaders"]]==[a["count"] for a in packet["subshaders"]]
        need(o["subshader_topology_exact"])
        controls={};o["same_run_controls"]=controls
        for i,(x,b) in enumerate(zip(packet["controls"],r["controls"],strict=True)):
            need(x["ordinal"]==b["ordinal"]==i and b["built"] and b["compiler_errors"]==0 and sha((P/f"control{i}.shader").read_bytes())==x["sha256"])
            data=(P/f"controlbundle{i}"/"wm01-control").read_bytes();need(0<len(data)<=128*1024**2 and sha(data)==b["bundle_sha256"])
            e=UnityPy.load(data);owner=[q for q in e.objects if q.type.name=="AssetBundle"];need(len(owner)==1)
            a=serialized_container(owner[0],owner[0].read_typetree(),{"wm01_control":"Shader"},{})
            t=a["wm01_control"].read_typetree();zz=t["m_ParsedForm"];need(zz["m_Name"]==x["name"] and list(t["platforms"])==[18])
            (pl,sg),=list(decoded_platforms(t));need(pl==18);ee=records(sg);pp=[p for sub in zz["m_SubShaders"] for p in sub["m_Passes"]];need(len(pp)==1)
            folder=P/f"decode-control{i}";folder.mkdir(mode=0o700);actual=sample.pass_modules(pp[0],ee,decoder,folder,binding_audit=True);tables=adapt.cal.metadata_tables(pp[0],ee)
            key=x["compiler"]+"_"+x["kind"]
            controls[key]=adapt.cal.calibrate(tables,actual["4"]) if x["kind"]=="calibration" else adapt.shared.calibrate_control(tables,actual["4"])
        for compiler in ("dxc","default"):
            need(controls[compiler+"_calibration"]["image_candidates"]==controls[compiler+"_calibration"]["sampler_candidates"]==["tag08_set0_low8"] and controls[compiler+"_shared"]["shared_sentinel_calibrated"] is True and controls[compiler+"_shared"]["shared_sentinel"]==-1)
        tmp=P/"decoded";tmp.mkdir(mode=0o700);cache={}
        for i,(x,row) in enumerate(zip(packet["lanes"],rows,strict=True)):
            sub=z["m_SubShaders"][x["subshader"]];p=sub["m_Passes"][x["local_pass"]]
            row["lightmode"]=forward.tag_observation(p,x["mode"])
            row["source_tag_table_exact"]=layout.packed(p["m_State"]["m_Tags"])==layout.packed(x["expected_state"]["m_Tags"])
            row["diagnostic_pass_name_exact"]=p["m_State"]["m_Name"]==x["pass_name"]
            row["diagnostic_pass_name_casefold_exact"]=p["m_State"]["m_Name"].casefold()==x["pass_name"].casefold()
            row["lod_pass_type_exact"]=sub["m_LOD"]==x["expected_lod"] and p["m_Type"]==x["expected_type"]
            row["non_name_state_exact"]=layout.packed({k:v for k,v in p["m_State"].items() if k!="m_Name"})==layout.packed({k:v for k,v in x["expected_state"].items() if k!="m_Name"})
            v=base.lookup(stage_variants(p["progVertex"]),names,entries);f=base.lookup(stage_variants(p["progFragment"]),names,entries);row["combined_fragment_table"]=not bool(f)
            if not f:f=v
            def normalize(m):
                result={}
                for k,idx in m.items():result.setdefault(strip.projected(x,k),set()).update(idx)
                return result
            v=normalize(v);f=normalize(f);row["vertex_keys"]=base.prior.compare(x,set(v),flags);row["fragment_keys"]=base.prior.compare(x,set(f),flags)
            expected={frozenset(a["keywords"]):a["modules"] for a in x["variants"]};want=set(expected);valid=ambiguous=io=graph=compatible=0
            row["state_differing_fields"]=[k for k in sorted(set(p["m_State"])|set(x["expected_state"])) if k!="m_Name" and layout.packed(p["m_State"].get(k))!=layout.packed(x["expected_state"].get(k))]
            tables=tables_by_key(p,names,entries,COUNTS[i]) if i in AFFECTED else shadow.tables_by_key(p,names,entries) if i in (2,6) else integrated.remaining.tables_by_key(p,names,entries,COUNTS[i])
            extra={frozenset(y["keywords"]) for y in x["variants"] if y["diagnostic_addition"]};need(len(extra)==ADDED[i]);new_valid=new_io=new_graph=0
            for k in want&v.keys()&f.keys():
                a=shadow.decode(v[k]|f[k],entries,decoder,tmp,cache)
                if len(a["0"])!=1 or len(a["4"])!=1:ambiguous+=1;continue
                valid+=1;new_valid+=k in extra;c=sample.compare_modules(expected[k],a);compatible+=c["interstage_compatible"]
                exact=all(c[j] for j in ("vertex_inputs_exact","vertex_outputs_exact","fragment_inputs_exact","fragment_outputs_exact"));io+=exact;new_io+=exact and k in extra
                checks=[adapt.shared.check_table(t,aa,expected[k]["4"],controls[x["compiler"]+"_shared"]) for key,ts in tables.items() if strip.projected(x,key)==k for t in ts for aa in a["4"]]
                exact_graph=bool(checks) and all(q["extended_metadata_map_exact"] and q["original_named_edges_exact"] for q in checks);graph+=exact_graph;new_graph+=exact_graph and k in extra
            row.update(decoded_pairs=valid,ambiguous_pairs=ambiguous,exact_io_pairs=io,compatible_pairs=compatible,named_graph_exact_pairs=graph,diagnostic_decoded_pairs=new_valid,diagnostic_exact_io_pairs=new_io,diagnostic_named_graph_exact_pairs=new_graph,original_decoded_pairs=valid-new_valid,original_exact_io_pairs=io-new_io,original_named_graph_exact_pairs=graph-new_graph)
        o.update(decoded_pairs=sum(x["decoded_pairs"] for x in rows),exact_vertex_keys=sum(x["vertex_keys"]["exact_matches"] for x in rows),exact_fragment_keys=sum(x["fragment_keys"]["exact_matches"] for x in rows))
        need(o["properties_exact"] and r["registered"]==r["rejected"]==0)
        need(all(x["lightmode"]["casefold_exact"] and x["diagnostic_pass_name_casefold_exact"] and x["lod_pass_type_exact"] and x["decoded_pairs"]==COUNTS[i] and x["ambiguous_pairs"]==0 and all(x[z]["missing"]==x[z]["unexpected"]==x[z]["flag_mismatches"]==x[z]["missing_declared_flags"]==0 for z in ("vertex_keys","fragment_keys")) and x["compiler_callbacks"][0]["missing_original"]==x["compiler_callbacks"][0]["removed_original"]==x["compiler_callbacks"][0]["unexpected_kept"]==0 for i,x in enumerate(rows)))
        o.update(source_named_graph_exact_pairs=sum(x["named_graph_exact_pairs"] for x in rows),source_exact_io_pairs=sum(x["exact_io_pairs"] for x in rows),source_compatible_pairs=sum(x["compatible_pairs"] for x in rows))
        o.update(diagnostic_decoded_pairs=sum(x["diagnostic_decoded_pairs"] for x in rows),diagnostic_exact_io_pairs=sum(x["diagnostic_exact_io_pairs"] for x in rows),diagnostic_named_graph_exact_pairs=sum(x["diagnostic_named_graph_exact_pairs"] for x in rows),original_decoded_pairs=sum(x["original_decoded_pairs"] for x in rows),original_exact_io_pairs=sum(x["original_exact_io_pairs"] for x in rows),original_named_graph_exact_pairs=sum(x["original_named_graph_exact_pairs"] for x in rows))
        need(o["source_named_graph_exact_pairs"]==o["source_compatible_pairs"]==692 and o["source_exact_io_pairs"]==652 and o["diagnostic_decoded_pairs"]==o["diagnostic_exact_io_pairs"]==o["diagnostic_named_graph_exact_pairs"]==168 and o["original_decoded_pairs"]==o["original_named_graph_exact_pairs"]==524 and o["original_exact_io_pairs"]==484)
        need(all(x["original_exact_io_pairs"]==BASE_IO[i] and x["state_differing_fields"]==BASE_STATE[i] and x["source_tag_table_exact"] and x["compatible_pairs"]==COUNTS[i] and x["named_graph_exact_pairs"]==COUNTS[i] for i,x in enumerate(rows)))
        o.update(original_per_pass_io_nonregression=True,original_per_pass_state_difference_nonregression=True,original_shadow_io_nonexact_pairs=40,original_shadow_io_exact_pairs=8,unassigned_declaration_keys=1340)
        o.update(status="OBSERVED_WM01_EXPANDED_692_UNITY_IMPORT",phase="complete",candidate_bundle_verified=True,original_shader_programs_installed=False,preserved_consumer_admitted_for_repair=False,full_seven_pass_candidate_verified=True)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="multi_keyword_domain_contract" if str(e)=="multi_keyword_domain_contract" else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_EXPANDED_692_UNITY_VERIFY "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_WM01_EXPANDED_692_UNITY_IMPORT" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_affected_counts(self):
        self.assertEqual([original.COUNTS[i]+EXTRA[i] for i in range(7)],COUNTS)
        self.assertEqual(sum(COUNTS),692);self.assertEqual(sum(ADDED),168);self.assertEqual(sum(EXTRA),128);self.assertEqual(sum(BASE_IO),484);self.assertEqual(sum(COVERS)-sum(COUNTS),1340)
    def test_fail_closed_router(self):
        with self.assertRaises(ValueError):router(["A"],[0],[(frozenset({0}),"body")],0)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"));p.add_argument("--manifest",type=Path);p.add_argument("--tool",type=Path);p.add_argument("--stage",type=Path);p.add_argument("--decoder",type=Path);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    return stage(a) if a.mode=="stage" else verify(a.stage,a.out,a.run_id,a.decoder)
if __name__=="__main__":raise SystemExit(main())
