"""Distinct active original rank: actual source mesh/material fidelity and shader recovery.
No rank-one renderer re-selection; source and same-export data never leave runner.
The prior complete census is an admission constraint, not proof of game visibility.
Fresh exact rank identity and two graphs are necessary since private identities
were not persisted. Source program translation is not engine-bound shader proof.
"""
from __future__ import annotations
import argparse,contextlib,hashlib,json,math,os,struct,tempfile
from collections import Counter,defaultdict
from pathlib import Path
from tools.gt_active_dummy_graphs import audit as active
from tools.gt_shader_fanout import audit as fanout,source_join
from tools.gt_top_original_renderer import probe as graph
from tools.gt_original_light_hierarchy.audit import Graph,Unresolved
from scripts import gt_restore_first_shader_priority as priority
from scripts import t3_original_renderer_shader_impact as original
from scripts import gt_original_921_all_variants as variants
from scripts import gt_original_921_keyword_routes as routes
from scripts import gt_verify_original_mesh_export as geometry
from scripts.b21_scene_lightmap_links import PIN
from scripts.a12_probe_original_blur_passes import SHADER_OWNERS
from scripts.w1_stage_zip2_owners import fingerprint
from scripts.gt_zip2_payloads import manifest,ZIP2_SHA
from scripts.w1_probe_original_shader_links import resolve_pointer
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from scripts.b44_verify_material_colors import normalize_colors
from scripts.w1_recover_graphics_programs import decoded_platforms,records,translate
from scripts.w1_recover_depth_passes import linked_program,stage_variants,variant_key
from scripts.t3_original_top_shader_dxbc_feasibility import summarize

STATUS="OBSERVED_DISTINCT_ACTIVE_RANK_SOURCE_RECOVERY_AND_PAYLOAD_CONTRACT"
HISTORY=Path("clients/GT/sessions/20261129-top-material-engine-context/actual-46536130837.json")
EXPECTED=dict(source_rank=2,actual_export_rank=3,active_exact_single_slot_graphs=2,renderer_slots=254)
FALSE=dict(active.FALSE,source_mesh_geometry_bytes_verified=False,original_material_texture_payload_verified=False,
           original_shader_program_installed=False,original_shader_full_equivalence_verified=False,
           original_runtime_keyword_selection_verified=False,actual_original_editor_draw_verified=False)
need=active.need
REJECT={"source_single_material","renderer_owner_reciprocity","source_filter_population","source_filter_owner",
        "source_mesh_null","source_mesh_class","mesh_owner_not_in_authenticated_stage","mesh_owner_SHA",
        "typed_trace_unavailable","trace_population"}
def history():
    q=json.loads(HISTORY.read_text())
    r=q["actual_report"]
    need(q["run"]==46536130837 and q["head"]=="e28daacf1f766f9123f11f3503277e753766f47e"
         and r["status"]==active.STATUS and r["selected_distinct_rank"]==EXPECTED
         and r["white_mesh_repair_verified"] is False and r["same_export_instance_verified"] is True,"prior_admission")
    return r

def choose_rank(index,prior):
    hits=[(k,q,row) for k,(q,row) in index.items() if row["source_rank"]==2]
    need(len(hits)==1,"distinct_rank_identity")
    sh,q,row=hits[0]
    old=[x for x in prior["rank_rows"] if x["source_rank"]==2]
    need(len(old)==1 and row["source_scene_slots"]==old[0]["source_scene_slots"]==121
         and row["actual_export_rank"]==old[0]["actual_export_rank"]==3
         and row["renderer_slots"]==old[0]["renderer_slots"]==254
         and row["material_documents"]==old[0]["material_documents"],"distinct_rank_shape")
    return sh,q,row

def f32(v):
    need(type(v) in (int,float) and math.isfinite(v),"property_float")
    return struct.pack("<f",v)

def scalar_map(entries,exported,integer=False):
    if exported and type(entries) is dict:entries=list(entries.items())
    need(type(entries) is list,"scalar_property_schema")
    result={}
    for row in entries:
        if isinstance(row,(list,tuple)) and len(row)==2:k,v=row
        elif type(row) is dict and set(row)=={"m_First","m_Second"}:k,v=row["m_First"],row["m_Second"]
        elif exported and type(row) is dict and len(row)==1:k,v=next(iter(row.items()))
        else:raise ValueError("scalar_property_schema")
        need(type(k) is str and bool(k) and k not in result,"scalar_property_identity")
        if integer:
            need(type(v) is int and -(1<<31)<=v<(1<<31),"integer_property_value")
            result[k]=v
        else:result[k]=f32(v)
    return result

def compare_map(a,b):
    return dict(source=len(a),exported=len(b),matched=sum(a[k]==b[k] for k in a.keys()&b.keys()),
                missing=len(a.keys()-b.keys()),unexpected=len(b.keys()-a.keys()),
                changed=sum(a[k]!=b[k] for k in a.keys()&b.keys()))

def material_values(a,b):
    src,exp=a["m_SavedProperties"],b["m_SavedProperties"]
    x=normalize_colors(src["m_Colors"]);y=normalize_colors(exp["m_Colors"],exported=True)
    col=lambda m:{k:tuple(f32(v) for v in vs) for k,vs in m.items()}
    return dict(colors=compare_map(col(x),col(y)),
                floats=compare_map(scalar_map(src["m_Floats"],False),scalar_map(exp["m_Floats"],True)),
                ints=compare_map(scalar_map(src.get("m_Ints",[]),False,True),scalar_map(exp.get("m_Ints",[]),True,True)))

def check_texture_slot(sp,ep,owner,mg,ext,tx,lookup):
    orig,uv=sp;actual,ev=ep
    if uv is None or ev is None or tuple(map(f32,uv))!=tuple(map(f32,ev)):return "uv_mismatch"
    fid,guid,kind=actual;fileid,pathid=orig
    if not pathid:return "null_exact" if (fileid,fid,guid,kind)==(0,0,"0"*32,0) else "pointer_mismatch"
    target=resolve_pointer(owner,ext,dict(m_FileID=fileid,m_PathID=pathid))
    typ=lookup(target)
    if typ is None:return "target_owner_or_class_unverified"
    if typ!="Texture2D":return "other_typed_texture_class_unverified"
    if (28,*target) not in tx:return "texture2d_trace_unavailable"
    ef,eg,et=tx[(28,*target)]
    if kind==0:ok=fid==ef and guid=="0"*32 and mg==eg and et in ("2","3")
    else:ok=(fid,guid,str(kind))==(ef,eg,et) and kind in (2,3)
    return "texture2d_pointer_exact" if ok else "pointer_mismatch"

def selected_graphs(a,prior,out):
    import UnityPy
    p={};queue,src=priority.real_authenticated_queue(a.original,a.manifest,a.project,a.w1,a.b02,private_source_graph=p)
    exported,ranked=fanout.scan(a.project);joint=source_join.join(queue,src,exported,ranked)
    sh,q,row=choose_rank(active.indexed_priority(queue,joint),prior)
    w1,b02,rt=[json.loads(f.read_text()) for f in (a.w1,a.b02,a.renderer_trace)]
    need(all(x["schema_version"]==1 for x in (w1,b02,rt)) and graph.GUID.fullmatch(w1["export_instance"])
         and w1["export_instance"]==b02["export_instance"]==rt["export_instance"],"same_export_instance")
    mt=graph.trace_map(w1,{21,48});rr=graph.trace_map(rt,{23,33,43});tx=graph.trace_map(b02,{28})
    sg=q["exported_Shader_GUID"];need(mt[(48,*sh)]==(4800000,sg,"3"),"shader_pointer")
    root=a.original/"Raft_Data";cache={}
    pins=dict(PIN);pins.update({k:SHADER_OWNERS[k] for k in (*original.SHADER_OWNERS_SELECTED,"globalgamemanagers.assets")})
    def load(owner):
        need(owner in pins,"mesh_owner_not_in_authenticated_stage")
        if owner not in cache:
            path=root/owner
            need(path.is_file() and not path.is_symlink() and fingerprint(path)==pins[owner],"mesh_owner_SHA")
            cache[owner]=UnityPy.load(str(path)).file
        return cache[owner]
    by_scene=defaultdict(list)
    for scene,rid,cls,mat in p["edges"]:
        if p["materials"].get(mat)==sh:by_scene[scene].append((rid,cls,mat))
    need(sum(map(len,by_scene.values()))==121,"distinct_source_slots")
    c=Counter();rejected=Counter();candidates=[];private={}
    for scene in PIN:
        if not by_scene[scene]:continue
        f=load(scene);g=Graph(list(f.objects.values()));ext=[x.path for x in f.externals]
        for rid,cls,mat in by_scene[scene]:
            status,owner=active.context(g,rid);c[status]+=1
            if status!="active" or cls!="MeshRenderer":continue
            c["active_mesh"]+=1
            try:
                d=g.body(rid)
                if len(d["m_Materials"])!=1:
                    c["multi"]+=1;continue
                keys=active.mesh_source(g,scene,owner,rid,mat,ext,load)
            except (Unresolved,ValueError,KeyError,TypeError,AttributeError,IndexError) as e:
                rejected[str(e) if str(e) in REJECT else "source_graph_other_unresolved"]+=1;continue
            try:
                need(all(keys[i] in rr for i in (0,1,3)) and keys[2] in mt,"typed_trace_unavailable")
                target=tuple(graph.native_key((rr if i!=2 else mt)[k]) for i,k in enumerate(keys))
                rkey=(scene,rid);tree=p["material_trees"][mat]
                need(rkey not in private,"source_graph_alias")
                candidates.append((2,rkey,target,tree,sg))
                private[rkey]=dict(source_keys=keys,export_keys=target,material=tree)
            except (ValueError,KeyError,TypeError) as e:
                rejected[str(e) if str(e) in REJECT else "source_trace_other_unresolved"]+=1
        cache.pop(scene,None)
    good,bad=active.join_exact_candidates(a.project,candidates)
    need(c["active"]==c["active_mesh"]==92 and c["hierarchy_inactive"]==29
         and not(c["renderer_disabled"] or c["unknown"]) and len(good)==2 and len(candidates)==2
         and sum(rejected.values())==90 and not c["multi"] and not bad,"prior_active_shape")
    out.update(source_rank=2,actual_export_rank=3,original_scene_slots=121,actual_export_renderer_slots=254,
               active_source_mesh_slots=92,exact_active_graphs=2,remaining_active_source_graph_rejections=dict(rejected),
               same_export_instance_verified=True,prior_selected_rank_reauthenticated=True)
    return sh,[private[k] for rank,k in sorted(good)],load,tx

def payload_contract(a,selected,load,tx,out):
    rec=manifest(a.manifest.parent)
    wanted=defaultdict(set)
    for c in selected:
        for guid,fid in c["export_keys"]:wanted[guid].add(fid)
    docs=graph.actual_docs(a.project,wanted)
    mesh_ids={c["export_keys"][3][0] for c in selected};mesh_paths=geometry.index_project(a.project,mesh_ids)
    results=[];materials={};meshes={}
    def lookup(key):
        try:
            obj=load(key[0]).objects.get(key[1])
            return None if obj is None else obj.type.name
        except (ValueError,KeyError,TypeError,AttributeError,IndexError):return None
    for case in selected:
        sk=case["source_keys"];rk,fk,mk,xk=case["export_keys"]
        m=sk[2][1:];x=sk[3][1:];mat=case["material"];source_mesh=load(x[0]).objects[x[1]]
        need(source_mesh.type.name=="Mesh" and docs[mk][0]==21,"source_payload_class")
        if x not in meshes:
            try:
                tree=source_mesh.read_typetree()
                name,_,size=geometry.source_stream_descriptor(tree["m_StreamData"])
                if size and not (a.original/"Raft_Data"/name).is_file():
                    meshes[x]=dict(status="stream_not_prepared",geometry_fields_compared=0)
                else:
                    src=geometry.source_geometry(tree,a.original/"Raft_Data",rec,set())
                    exp=geometry.export_geometry(mesh_paths[xk[0]],xk[1]);diff,zeros=geometry.compare_geometry(src,exp)
                    need(src["vertex_count"]>0 and src["vertex_buffer"][0]>0 and src["index_buffer"][0]>0,"empty_mesh_payload")
                    meshes[x]=dict(status="MATCH" if not diff else "MISMATCH",geometry_fields_compared=len(src),
                                   mismatched_fields=diff,negative_zero_equivalences=zeros)
            except (ValueError,KeyError,TypeError,AttributeError,IndexError) as e:
                meshes[x]=dict(status="geometry_unresolved",geometry_fields_compared=0)
        if m not in materials:
            try:
                exp=docs[mk][1];prop=material_values(mat,exp)
                atex=normalize_texenvs(mat["m_SavedProperties"]["m_TexEnvs"])
                btex=normalize_texenvs(exp["m_SavedProperties"]["m_TexEnvs"],exported=True)
                ext=[v.path for v in load(m[0]).externals]
                tex=Counter({"missing_slot":len(atex.keys()-btex.keys()),"unexpected_slot":len(btex.keys()-atex.keys())})
                for key in atex.keys()&btex.keys():
                    tex[check_texture_slot(atex[key],btex[key],m[0],mk[0],ext,tx,lookup)]+=1
                materials[m]=dict(status="OBSERVED",values=prop,texture_slots=dict(tex),
                                  source_texture_slots=len(atex),exported_texture_slots=len(btex),
                                  original_saved_keywords_exact=graph.keywords(mat)==graph.keywords(exp))
            except (ValueError,KeyError,TypeError,AttributeError,IndexError,OverflowError):
                materials[m]=dict(status="material_property_schema_unresolved")
        results.append(dict(mesh=meshes[x],material=materials[m]))
    out.update(selected_graphs=len(results),distinct_meshes=len(meshes),distinct_materials=len(materials),
               exact_mesh_geometry_graphs=sum(r["mesh"]["status"]=="MATCH" for r in results),
               source_mesh_geometry_bytes_verified=all(r["mesh"]["status"]=="MATCH" for r in results),
               payload_observations=results,texture_payload_bytes_checked=False)

def recover_program(a,sh,selected,load,out):
    obj=load(sh[0]).objects.get(sh[1]);need(obj is not None and obj.type.name=="Shader","source_shader_class")
    raw=obj.get_raw_data();need(0<len(raw)<=128*1024*1024,"shader_raw_extent")
    # The existing 121-slot profile is used only after exact source rank/typed trace join.
    tree=obj.read_typetree();parsed=tree["m_ParsedForm"]
    need(parsed["m_Name"]==variants.SOURCE_PROFILES["vegetation"][3],"distinct_source_shader_profile")
    tables=[records(parts) for platform,parts in decoded_platforms(tree) if platform==4]
    need(len(tables)==1,"source_d3d11_table")
    table=tables[0];summary=summarize(parsed,table)
    topology=(summary["original_source_Shader48_pass_count"],summary["matched_vertex_fragment_permutation_pairs"],
              summary["unmatched_vertex_permutations"],summary["distinct_original_linked_D3D11_programs"])
    need(0<topology[0]<=16 and 0<topology[1]<=512 and 0<=topology[2]<=512 and 0<topology[3]<=512
         and summary["unmatched_fragment_permutations"]==0 and summary["non_normal_passes_not_stage_linked"]==0,"source_topology_budget")
    out.update(source_shader_typed_raw_identity_verified=True,source_topology=dict(passes=topology[0],paired_routes=topology[1],
               unmatched_vertex=topology[2],distinct_programs=topology[3]))
    pairs,orphans,passes,unique=variants.enumerate_all(parsed,table,variants=stage_variants,permutation=variant_key,linker=linked_program,topology=topology)
    with tempfile.TemporaryDirectory(prefix="gt-distinct-rank-private-",dir=a.out.parent) as temp:
        root=Path(temp);program_dirs={};success=Counter()
        out["phase"]="exact_source_stage_translation"
        for i,(ident,item) in enumerate(unique.items()):
            folder=root/("program-%03d"%i);folder.mkdir(mode=0o700);program_dirs[ident]=folder.name
            # A digest is used privately to authenticate source program bytes, not emitted.
            report=translate(item["source_code"],item["stage"],folder)
            need(report["dxbc_sha256"]==ident[1]==hashlib.sha256(item["source_code"]).hexdigest(),"source_program_digest")
            for k in ("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid"):
                success[k]+=int(report.get(k) is True)
        out["source_stage_translation_counts"]=dict(success)
        need(all(success[k]==len(unique) for k in ("vulkan11_valid","hlsl_recovered","roundtrip_vulkan11_valid")),"source_stage_translation_incomplete")
        out["phase"]="exact_source_keyword_and_fixed_state"
        packet,route_report=routes.keyword_routes(parsed,pairs,orphans,passes)
        # Record exact route eligibility for the two original saved materials,
        # using only the explicit directional diagnostic context, not runtime guesses.
        possible=0
        for c in selected:
            try:graph.select_route(packet,graph.keywords(c["material"]));possible+=1
            except (ValueError,KeyError,TypeError):pass
        out["saved_material_explicit_pass0_route_graphs"]=possible
        for row in packet:
            for route in row["routes"]:
                for stage in ("vs","fs"):route[stage]=program_dirs[route[stage]]
        layout,layout_report=routes.shaderlab_layout(parsed,passes,expected_property_count=variants.SOURCE_PROFILES["vegetation"][1])
        (root/"private-layout.txt").write_text(layout,encoding="utf8")
        out["source_layout_census"]=layout_report
        out["phase"]="exact_routed_stage_compilation"
        route_report["validated_exact_routed_stage_compilations"]=routes.compile_routed_stages(packet,root)
        need(route_report["validated_exact_routed_stage_compilations"]==2*len(pairs),"source_route_compile_count")
        out["source_keyword_route_coverage"]=route_report
        out["phase"]="source_parameter_and_resource_rebind"
        report=variants.stage_parameter_records(pairs,orphans,passes,table,root,program_dirs)
        need(report["original_variant_stages_with_parameter_records"]==2*len(pairs)+len(orphans),"source_parameter_population")
        # stage_parameter_records returns only its pre-reviewed aggregate counters.
        out["source_variant_parameter_records"]=report
    out.update(source_program_recovery_verified=True,status=STATUS,phase="complete",
               source_route_byte_match_is_not_unity_compiler_match=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("original","manifest","project","w1","b02","renderer-trace","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    need(not a.out.exists() and not any(x.is_symlink() for x in (a.out,*a.out.parents))
         and not a.out.resolve().is_relative_to(a.original.resolve()) and not a.out.resolve().is_relative_to(a.project.resolve()),"unsafe_report")
    out=dict(status="INCONCLUSIVE",phase="prior_admission",**FALSE)
    safe={"prior_admission","distinct_rank_identity","distinct_rank_shape","same_export_instance","shader_pointer","distinct_source_slots","prior_active_shape",
          "source_payload_class","source_shader_class","shader_raw_extent","distinct_source_shader_profile","source_d3d11_table","source_topology_budget",
          "source_program_digest","source_stage_translation_incomplete","source_route_compile_count","source_parameter_population"}
    try:
        prior=history()
        with open(os.devnull,"w") as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
            out["phase"]="fresh_selected_rank_and_two_exact_graphs"
            sh,selected,load,tx=selected_graphs(a,prior,out)
            out["phase"]="same_export_mesh_material_payload_contract"
            payload_contract(a,selected,load,tx,out)
            out["phase"]="exact_source_shader_program_inventory"
            recover_program(a,sh,selected,load,out)
    except Exception as e:
        out.update(status="INCONCLUSIVE",failure_reason=str(e) if str(e) in safe else "private_failure_"+type(e).__name__)
    with a.out.open("x",encoding="utf8") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    print("GT_DISTINCT_ACTIVE_RANK_RECOVERY "+json.dumps(out,sort_keys=True))
    return 0 if out["status"]==STATUS else 2
if __name__=="__main__":raise SystemExit(main())
