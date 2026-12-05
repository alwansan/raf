"""Integrated seven-pass original program candidate. Preserve proven per-pass compiler paths.
Private staging only; no runtime/engine route admission.
"""
import argparse,contextlib,copy,json,re,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from tools.white_mesh_batch import wm01_forward_restricted_routers as forward
from tools.white_mesh_batch import wm01_remaining_restricted_routers as remaining
from tools.white_mesh_batch import wm01_shadow_default_routers as shadow
from tools.white_mesh_batch import wm01_shadow_adapter_groups as adapt
from tools.white_mesh_batch import wm01_keyword_strip_probe as strip
from tools.white_mesh_batch import wm01_multi_keyword_cover as cover
from tools.white_mesh_batch import wm01_recovered_shadow_routes as base
from tools.white_mesh_batch import wm01_direct_multi_layout_repair as repair
from tools.white_mesh_batch import wm01_direct_multi_layout_import as layout
P=base.P;need=base.need;sha=base.sha
domain=base.domain;param=base.param;compose=base.compose;pinned=base.pinned;sample=base.sample
def history():
    remaining.history();shadow.history()
    a=json.loads(Path("clients/WHITE_MESH/actual-47484937681.json").read_text());q=a["observation"];s=a["stage"]
    need(a["run"]==47484937681 and a["job"]==145564293103 and a["head"]=="dd389812ea0bf8b1180e5e4cc8bede1498deaaa6" and a["conclusion"]=="success" and a["authored_controls"]==7 and a["artifact"]["id"]==15918013101)
    need(s["source_owners_rehashed"] is True and s["remaining_exact_original_pairs_staged"]==356 and q["source_bundles_built"]==3 and q["source_decoded_pairs"]==q["source_exact_io_pairs"]==q["source_named_graph_exact_pairs"]==356)
    a=json.loads(Path("clients/WHITE_MESH/actual-47473608100.json").read_text());q=a["observation"]
    need(a["run"]==47473608100 and a["conclusion"]=="success" and a["head"]=="ea5078d16437b4f84d9a2f5f3cba9eb37b137288" and q["decoded_pairs"]==q["named_graph_exact_pairs"]==48 and q["exact_io_pairs"]==8)
    a=json.loads(Path("clients/WHITE_MESH/actual-47479784737.json").read_text());q=a["observation"]
    need(a["conclusion"]=="success" and a["head"]=="ac390d71607c11d92f51ad85dddf9dc7a1b23f03" and q["decoded_pairs"]==524 and q["subshader_topology_exact"] is True)
def recover(parsed,table,distinct,routes,root,measurements,out):
    from scripts.w1_recover_graphics_programs import translate
    from scripts.a12_shader_parameter_decode import parse_parameter_blob
    from scripts.t3_spirv_interface_name_drift import read_reflection
    need(not P.exists());P.mkdir(mode=0o700)
    passes=[p for sub in parsed["m_SubShaders"] for p in sub["m_Passes"]]
    names=parsed["m_KeywordNames"];flags=parsed["m_KeywordFlags"]
    selected=[];tasks=[];indices=set();identities=set()
    for pi in range(7):
        v,f,p,ov,of=routes[pi]
        need(len(p)==cover.COUNTS[pi] and measurements[pi]["light_mode"]==cover.MODES[pi])
        for k in sorted(p,key=repr):
            vn=len(tasks)
            for stage,r in ((1,v[k]),(0,f[k])):
                tasks.append((len(tasks),pi,stage,k,r,passes[pi]));indices.add(r["parameter_index"]);identities.add(r["ident"])
            selected.append((pi,frozenset(domain.route.keyword_key(k,len(names))),v[k],f[k],vn,vn+1))
    need(len(tasks)==1048 and len(selected)==524 and all(x in distinct for x in identities))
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
    need(len(results)==1048 and all(r["accepted"] for r in results))
    pair_tasks=[(pi,v,f,results[vn],results[fn]) for pi,k,v,f,vn,fn in selected]
    with ThreadPoolExecutor(max_workers=4) as pool:
        check=list(pool.map(lambda t:param.pair_result(t[1],t[2],t[3],t[4],dirs,bound),pair_tasks))
    need(all(r["accepted"] for r in check));out["integrated_pairs_bound_exact"]=len(check)
    out["phase"]="integrated_exact_pair_compose";composed=tmp/"composed";composed.mkdir(mode=0o700)
    with ThreadPoolExecutor(max_workers=4) as pool:
        rr=list(pool.map(lambda x:compose.combined_pair(x,dirs,bound,composed,pinned_varyings=True,stage_guard_probe=True),enumerate(pair_tasks)))
    out["integrated_offline_pair_census"]=compose.summarize(rr)
    need(all(pinned.exact_interstage(r) and all(r[k] for k in ("vertex_io_locations_exact","fragment_io_locations_exact","vertex_resource_names_types_exact","fragment_resource_names_types_exact")) for r in rr))
    return selected,composed
def shadow_bodies(selected,composed,out):
    s,q=shadow.history();rawstage,rawq=adapt.history()
    entries=[]
    for i,(pi,k,*_) in enumerate(selected):
        if pi not in (2,6):continue
        folder=composed/f"pair-{i:04d}"
        code=(folder/"combined.hlsl").read_text()
        modules={str(model):adapt.signature(folder/(suffix+".spv")) for model,suffix in ((0,"vert"),(4,"frag"))}
        entries.append((i,pi,k,code,modules))
    grouped=adapt.prior.groups(entries)
    need(len(grouped)==24 and [len(g) for g in grouped]==rawstage["shadow_body_group_population"])
    bodies={};rows=[]
    for group,g in enumerate(grouped):
        i,pi,k,code,modules=g[0];folder=composed/f"pair-{i:04d}"
        need(all(e[4]==modules for e in g))
        if rawq["rows"][2+group*2]["bundle_built"]:
            text,r=shadow.raw_default(code,folder,pi)
            r["mode"]="previous_raw_success_to_default"
        else:
            program,r=adapt.adapt(code,folder,pi,allow_unguarded=group in (10,11))
            text=shadow.body(program) if program is not None else None;r["mode"]="previous_adapter_success"
        rows.append(dict(group=group,source_pass=pi,population=len(g),staged=text is not None,**r))
        if text is not None:
            for ordinal,*_ in g:bodies[ordinal]=text
    out.update(shadow_router_body_groups=rows,shadow_router_admitted_pairs=len(bodies),shadow_router_group_count=sum(r["staged"] for r in rows))
    # The two full routers are fail-closed; never insert a substitute body.
    need(len(bodies)==48)
    return bodies
def hook(parsed,table,distinct,routes,root,measurements,out):
    from scripts.w1_depth_shaderlab import tags,render_state
    selected,composed=recover(parsed,table,distinct,routes,root,measurements,out)
    bodies=shadow_bodies(selected,composed,out);names=parsed["m_KeywordNames"];flags=parsed["m_KeywordFlags"];props=parsed["m_PropInfo"]["m_Props"]
    need(len(props)==27)
    shader_name="Hidden/WM01/IntegratedOriginalRoutes"
    lines=[f'Shader "{shader_name}" {{',"Properties {",*[repair.serialize_row(parsed,p) for p in props],"}"]
    lanes=[];subshaders=[]
    for si,sub in enumerate(parsed["m_SubShaders"]):
        lines.extend(["SubShader {","LOD "+str(sub["m_LOD"]),tags(sub["m_Tags"])])
        subshaders.append(dict(lod=sub["m_LOD"],tags=sub["m_Tags"],count=len(sub["m_Passes"])))
        for li,p in enumerate(sub["m_Passes"]):
            pi=len(lanes);subset=[(i,k) for i,(z,k,*_) in enumerate(selected) if z==pi]
            mode=cover.MODES[pi];keys=[k for _,k in subset];need(len(keys)==cover.COUNTS[pi])
            groups,fixed,superset=cover.plan(keys,flags);active=set().union(*keys)-fixed
            source=[];variants=[]
            for i,k in subset:
                folder=composed/f"pair-{i:04d}"
                code=bodies[i] if pi in (2,6) else (folder/"combined.hlsl").read_text()
                source.append((k,code))
                modules={str(model):adapt.signature(folder/(suffix+".spv")) for model,suffix in ((0,"vert"),(4,"frag"))}
                variants.append(dict(keywords=sorted(names[j] for j in k-fixed),modules=modules))
            if pi in (2,6):program=shadow.default_router(names,flags,source)
            elif pi in (0,4):program=forward.program(names,flags,source)
            else:program=remaining.program(names,flags,source)
            state=copy.deepcopy(p["m_State"]);need(state["m_LOD"]==sub["m_LOD"]);pass_name=f"WM01_PASS_{pi}";state["m_Name"]=pass_name;state["m_LOD"]=0
            lines.extend(["Pass {",render_state(state,allow_selective_color_mask=True),program,"}"])
            lanes.append(dict(ordinal=pi,source_pass=pi,mode=mode,pass_name=pass_name,subshader=si,local_pass=li,expected_state=copy.deepcopy(p["m_State"]),expected_type=p["m_Type"],expected_lod=sub["m_LOD"],fixed_names=sorted(names[j] for j in fixed),keywords=[dict(name=names[j],flag=flags[j]) for j in sorted(active)],variants=variants,candidate_keys=[dict(keywords=sorted(names[j] for j in k-fixed)) for k in superset],compiler="default" if pi in (2,6) else "dxc"))
        lines.append("}")
    lines.append("}");raw=("\n".join(lines)+"\n").encode();need(0<len(raw)<=128*1024**2 and [len(x["variants"]) for x in lanes]==cover.COUNTS)
    controls=[]
    for compiler in ("dxc","default"):
        for kind in ("calibration","shared"):
            data=adapt.cal.authored_shader(compiler) if kind=="calibration" else adapt.shared.source(compiler)
            i=len(controls);name=f"Hidden/WM01/{'BindingCalibration' if kind=='calibration' else 'SharedSampler'}/{compiler}"
            (P/f"control{i}.shader").write_bytes(data);controls.append(dict(ordinal=i,name=name,sha256=sha(data),compiler=compiler,kind=kind))
    (P/"candidate.shader").write_bytes(raw)
    (P/"input.json").write_text(json.dumps(dict(name=shader_name,sha256=sha(raw),lanes=lanes,properties=props,subshaders=subshaders,controls=controls),sort_keys=True)+"\n")
    out.update(integrated_domain_ready=True,integrated_projected_pass_keys=524,integrated_source_subshader_pass_counts=[s["count"] for s in subshaders],integrated_dxc_pairs=476,integrated_default_pairs=48)
def stage(manifest,out,run):
    history();need(re.fullmatch(r"[0-9]+-[0-9]+",run) is not None and not base.PROJECT.exists())
    a=SimpleNamespace(manifest=manifest,out=out,multi_probe=True,multi_unity_sample_run_id=None,multi_pinned_varyings=False,multi_pair_compose=False,multi_layout_fog_probe=False,multi_layout_import_run_id=None,multi_layout_repair=False,multi_state_layout=False,multi_route_layout=False,multi_parameters=False,multi_programs=False,multi_payload=False,multi_draw_inputs=False,binding_bundle=False,mesh_bundle=False,material_bundle=False,native_bundle=False,shader_bundle_run_id=None,shader_probe=False,texture_probe=False,vertex_probe=False)
    o=dict(status="INCONCLUSIVE",phase="start",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False)
    try:
        with tempfile.TemporaryFile(mode="w+",dir=out.parent) as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
            cover.prior.direct.run(a,o,multi_geometry_hook=lambda *args:cover.prior.observe(*args,program_hook=hook))
            need(o["source_owners_rehashed"] is True and o["integrated_domain_ready"] is True)
            packet=P/"input.json";d=json.loads(packet.read_text());d["run_id"]=run;packet.write_text(json.dumps(d,sort_keys=True)+"\n")
            o["status"]="PREPARED_INTEGRATED_ORIGINAL_ROUTES"
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="multi_keyword_domain_contract" if str(e)=="multi_keyword_domain_contract" else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_INTEGRATED_ORIGINAL_STAGE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="PREPARED_INTEGRATED_ORIGINAL_ROUTES" else 2
def verify(stage_path,out,run,decoder):
    o=dict(status="INCONCLUSIVE",phase="verify",game_runtime=False,original_payload_exported=False,physical_phone=False,XAPK=False,authored_shader_bodies=False,original_shader_programs_installed=False,engine_routes_verified=False)
    try:
        import UnityPy
        from tools.white_mesh_batch.d_android_native_bundle import serialized_container
        from scripts.w1_recover_graphics_programs import decoded_platforms,records
        from scripts.w1_recover_depth_passes import stage_variants
        s=json.loads(stage_path.read_text());need(s["status"]=="PREPARED_INTEGRATED_ORIGINAL_ROUTES" and s["source_owners_rehashed"] is True and s["integrated_projected_pass_keys"]==524)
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
            tables=shadow.tables_by_key(p,names,entries) if i in (0,2,4,6) else remaining.tables_by_key(p,names,entries,cover.COUNTS[i])
            for k in want&v.keys()&f.keys():
                a=shadow.decode(v[k]|f[k],entries,decoder,tmp,cache)
                if len(a["0"])!=1 or len(a["4"])!=1:ambiguous+=1;continue
                valid+=1;c=sample.compare_modules(expected[k],a);compatible+=c["interstage_compatible"]
                io+=all(c[j] for j in ("vertex_inputs_exact","vertex_outputs_exact","fragment_inputs_exact","fragment_outputs_exact"))
                checks=[adapt.shared.check_table(t,aa,expected[k]["4"],controls[x["compiler"]+"_shared"]) for key,ts in tables.items() if strip.projected(x,key)==k for t in ts for aa in a["4"]]
                graph+=bool(checks) and all(q["extended_metadata_map_exact"] and q["original_named_edges_exact"] for q in checks)
            row.update(decoded_pairs=valid,ambiguous_pairs=ambiguous,exact_io_pairs=io,compatible_pairs=compatible,named_graph_exact_pairs=graph)
        o.update(decoded_pairs=sum(x["decoded_pairs"] for x in rows),exact_vertex_keys=sum(x["vertex_keys"]["exact_matches"] for x in rows),exact_fragment_keys=sum(x["fragment_keys"]["exact_matches"] for x in rows))
        need(o["properties_exact"] and r["registered"]==r["rejected"]==0)
        need(all(x["lightmode"]["casefold_exact"] and x["diagnostic_pass_name_casefold_exact"] and x["lod_pass_type_exact"] and x["decoded_pairs"]==cover.COUNTS[i] and x["ambiguous_pairs"]==0 and all(x[z]["missing"]==x[z]["unexpected"]==x[z]["flag_mismatches"]==x[z]["missing_declared_flags"]==0 for z in ("vertex_keys","fragment_keys")) and x["compiler_callbacks"][0]["missing_original"]==x["compiler_callbacks"][0]["removed_original"]==x["compiler_callbacks"][0]["unexpected_kept"]==0 for i,x in enumerate(rows)))
        o.update(source_named_graph_exact_pairs=sum(x["named_graph_exact_pairs"] for x in rows),source_exact_io_pairs=sum(x["exact_io_pairs"] for x in rows),source_compatible_pairs=sum(x["compatible_pairs"] for x in rows))
        need(o["source_named_graph_exact_pairs"]==o["source_compatible_pairs"]==524 and o["source_exact_io_pairs"]==484)
        o.update(status="OBSERVED_INTEGRATED_ORIGINAL_ROUTES",phase="complete",original_shader_programs_installed=True)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="multi_keyword_domain_contract" if str(e)=="multi_keyword_domain_contract" else "private_failure")
    out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_INTEGRATED_ORIGINAL_VERIFY "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_INTEGRATED_ORIGINAL_ROUTES" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_compiler_paths(self):
        self.assertEqual(sum(cover.COUNTS[i] for i in (0,1,3,4,5)),476)
        self.assertEqual(sum(cover.COUNTS[i] for i in (2,6)),48)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"));p.add_argument("--manifest",type=Path);p.add_argument("--stage",type=Path);p.add_argument("--decoder",type=Path);p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    return stage(a.manifest,a.out,a.run_id) if a.mode=="stage" else verify(a.stage,a.out,a.run_id,a.decoder)
if __name__=="__main__":raise SystemExit(main())
