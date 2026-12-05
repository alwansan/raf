"""Private bounded genuine export of the original flagged cohort.

Rejoin direct source identities, not names. Export only direct owner union,
explicit original engine settings context and exact selected stream provider.
Other owner external references are measured, not silently assumed complete.
No original data, native GUID or raw exporter output is published.
"""
import argparse,contextlib,gc,json,os,re,shutil,unittest
from collections import Counter,defaultdict
from pathlib import Path,PurePosixPath
from tools.gt_full_b46_native_arrays import flagged_remaining_draw_stage as stage
from tools.gt_full_b46_native_arrays import flagged_renderer_context as ctx
from tools.gt_full_b46_native_arrays import flagged_same_export_graph_gate as gate
from tools.gt_full_b46_native_arrays import flagged_export_material_closure as material_closure
from tools.gt_full_b46_native_arrays import flagged_export_mesh_closure as mesh_closure
from tools.gt_full_b46_native_arrays import flagged_export_texture_closure as texture_closure
from tools.gt_full_b46_native_arrays import flagged_export_scene_context as scene_context
from tools.gt_full_b46_native_arrays import flagged_export_shader_closure as shader_closure
from tools.gt_full_b46_native_arrays import flagged_export_shader_candidate as shader_candidate
from tools.gt_full_b46_native_arrays import original_array_expanded_inputs as e
from tools.gt_original_light_hierarchy import audit as h
from tools.gt_remaining_scene_lighting.audit import kind

CAP=3*1024**3
ENGINE_CONTEXT={"globalgamemanagers","globalgamemanagers.assets"}
def need(ok,code):gate.need(ok,code)

def selected_owner_scope(rows,textures,known):
    seeds={k[0] for row in rows for k in row.values()}|{k[0] for k in textures}
    need(seeds and all(x in e.direct.OWNERS for x in seeds),"selected_owner_scope")
    owners=seeds|ENGINE_CONTEXT
    rels=sorted("Raft_Data/"+x for x in owners)
    need(all(rel in known for rel in rels),"owner_manifest")
    return seeds,rels

def external_scope(owners,external_tables,known):
    c=Counter();inside=set();outside=set();missing=set()
    for owner,refs in external_tables.items():
        need(owner in owners and isinstance(refs,list) and len(refs)<=10000,"external_table_scope")
        for raw in refs:
            name=PurePosixPath(raw.replace("\\","/")).name if isinstance(raw,str) else ""
            if not name or name in (".",".."):
                c["unrecognized_external_name"]+=1
            elif name in owners:
                inside.add(name);c["selected_owner_reference"]+=1
            elif "Raft_Data/"+name in known:
                outside.add(name);c["manifest_owner_outside_bounded_export"]+=1
            else:
                missing.add(name);c["external_name_not_in_manifest"]+=1
    return dict(external_occurrences=dict(c),distinct_selected_external_owners=len(inside),distinct_manifest_external_owners_outside_scope=len(outside),distinct_external_names_not_in_manifest=len(missing),full_external_table_closure_verified=not outside and not missing and not c["unrecognized_external_name"])

def budget(owner_bytes,provider_bytes,free):
    need(type(owner_bytes) is int and owner_bytes>0 and type(provider_bytes) is int and provider_bytes>0 and owner_bytes+provider_bytes<=CAP,"selected_export_budget")
    need(free>=owner_bytes+2*provider_bytes+3*1024**3,"private_disk_budget")
    return owner_bytes+provider_bytes

def build_rows(root,known,plan):
    import UnityPy
    cases=plan["selected"]+plan["remaining"]
    pairs={(tuple(x["mesh"]),tuple(x["material"])) for x in cases}
    textures={tuple(t) for x in cases for t in x["targets"]}
    need(len(pairs)==130 and len(textures)==49,"prior_pair_scope")
    mats={m for _,m in pairs};index=defaultdict(dict)
    for owner,pid in mats:index[owner][pid]="Material"
    material_shader={}
    for k,t,ext in e.objects(root,known,mats,index):
        shader=e.resolve_pointer(k[0],ext,t["m_Shader"])
        need(shader is not None and shader[0] in e.direct.OWNERS,"source_shader_identity")
        material_shader[k]=shader
    need(len(material_shader)==16 and len(set(material_shader.values()))==1,"source_material_shader_scope")
    sk=next(iter(material_shader.values()));idx={sk[0]:{sk[1]:"Shader"}}
    need(len(list(e.objects(root,known,{sk},idx)))==1,"source_shader_type")
    targets=ctx.original_renderers(root,known,pairs);rows=[]
    for owner,items in sorted(targets.items()):
        rel="Raft_Data/"+owner;rec=known[rel];path=root/"Raft"/rel
        need(e.zip2.fingerprint(path)==(rec[1],rec[2]),"source_owner_identity")
        env=UnityPy.load(str(path));f=env.file;ext=[x.path for x in f.externals];g=h.Graph(f.objects.values())
        for pid,(mesh,mat,k) in sorted(items.items()):
            need(k=="MeshRenderer" and kind(g.table[pid])==("MeshRenderer",23),"source_renderer_type")
            t=g.body(pid);go=h.local(t["m_GameObject"],g.table,{("GameObject",1)})
            ids=g.ids(go);need(pid in ids,"renderer_component_membership")
            filters=[i for i in ids if kind(g.table[i])==("MeshFilter",33)]
            need(len(filters)==1,"meshfilter_component_membership");fp=filters[0];ft=g.body(fp)
            need(h.local(ft["m_GameObject"],g.table,{("GameObject",1)})==go and e.resolve_pointer(owner,ext,ft["m_Mesh"])==mesh,"source_filter_mesh_rejoin")
            need(len(t["m_Materials"])==1 and e.resolve_pointer(owner,ext,t["m_Materials"][0])==mat,"source_renderer_material_rejoin")
            rows.append(dict(renderer=(owner,pid),filter=(owner,fp),mesh=mesh,material=mat,shader=material_shader[mat]))
        del g,f,env;gc.collect()
    gate.source_scope(rows)
    return rows,textures

def inventory(a,out):
    d=json.loads((e.BASE/"original-array-flagged-remaining-draw-actual-47446004571.json").read_text())
    n=json.loads((e.BASE/"original-array-null-mesh-context-actual-47448698046.json").read_text())
    q=json.loads((e.BASE/"original-array-flagged-same-export-graph-controls-actual-47452588364.json").read_text())
    need(d["actual_run"]==47446004571 and d["observed"]["full_cohort_draws_complete"] and d["observed"]["cumulative_chromatic_contribution"]==130 and n["actual_run"]==47448698046 and n["observed"]["mesh_pointer_states"]["canonical_null"]==41 and q["actual_run"]==47452588364 and q["controls_passed"]==9,"prior_receipts")
    prior={};out["phase"]="source_inventory";stage.inventory(a,prior)
    need(prior["phase"]=="complete" and prior["flagged_pairs"]==130 and prior["flagged_slots"]==630,"source_inventory")
    p=a.private.resolve();root=p/"source-owners";known=e.zip2.manifest(a.zip2)
    plan=json.loads((p/"flagged-payload-plan.json").read_text());need(plan["schema"]==3 and len(plan["providers"])==1,"private_plan")
    out["phase"]="private_source_graph";rows,textures=build_rows(root,known,plan)
    seeds,rels=selected_owner_scope(rows,textures,known)
    owner_bytes=sum(known[x][1] for x in rels);provider_bytes=sum(known[x][1] for x in plan["providers"])
    need(provider_bytes==1779131136,"selected_provider_identity")
    total=budget(owner_bytes,provider_bytes,shutil.disk_usage(p).free)
    import UnityPy
    external_tables={}
    for rel in rels:
        owner=rel.split("/")[-1]
        if owner=="globalgamemanagers":continue
        env=UnityPy.load(str(root/"Raft"/rel));external_tables[owner]=[x.path for x in env.file.externals];del env;gc.collect()
    census=external_scope({r.split("/")[-1] for r in rels},external_tables,known)
    packet=dict(schema=1,rows=rows,texture_targets=sorted(textures),owners=rels,providers=plan["providers"],owner_bytes=owner_bytes,provider_bytes=provider_bytes)
    (p/"actual-export-plan.json").write_text(json.dumps(packet,separators=(",",":")),encoding="utf8")
    need(e.direct.verify_staged(root,known)==819595355 and e.zip2.manifest(a.zip2)==known,"source_rehash")
    out.update(status="REJOINED_FLAGGED_BOUNDED_EXPORT_PLAN",phase="complete",source_unchanged=True,source_slots=630,source_pairs=130,source_materials=16,source_shaders=1,source_texture_targets=49,direct_source_owners=len(seeds),selected_serialized_and_context_owners=len(rels),selected_owner_bytes=owner_bytes,selected_provider_count=1,selected_provider_bytes=provider_bytes,selected_export_input_bytes=total,**census)

def assemble(a,out):
    p=a.private.resolve();root=p/"source-owners";known=e.zip2.manifest(a.zip2)
    plan=json.loads((p/"actual-export-plan.json").read_text());need(plan["schema"]==1 and e.zip2.manifest(a.providers)==known,"private_export_plan")
    gate.source_scope(plan["rows"]);need(len(plan["providers"])==1 and plan["provider_bytes"]==1779131136,"provider_scope")
    rels=plan["owners"];need(len(rels)==len(set(rels)) and set(rels)<=({"Raft_Data/"+n for n in e.direct.OWNERS}|{"Raft_Data/globalgamemanagers"}),"private_owner_scope")
    budget(sum(known[x][1] for x in rels),plan["provider_bytes"],shutil.disk_usage(p).free)
    dest=p/"export-input";data=dest/"Raft_Data";data.mkdir(parents=True)
    out["phase"]="source_owner_assembly"
    for rel in rels:
        rec=known[rel];target=dest/rel
        if rel=="Raft_Data/globalgamemanagers":
            e.zip2.stage(a.zip2,p/"source-context",[rel],byte_budget=CAP);source=p/"source-context"/"Raft"/rel
        else:source=root/"Raft"/rel
        need(e.zip2.fingerprint(source)==(rec[1],rec[2]),"source_owner_identity")
        shutil.copyfile(source,target);need(e.zip2.fingerprint(target)==(rec[1],rec[2]),"export_owner_identity")
    out["phase"]="selected_stream_assembly"
    z=e.zip2.stage(a.providers,p/"source-providers",plan["providers"],byte_budget=CAP)
    need(z["files_selected"]==1 and z["original_bytes_verified"]==1779131136,"provider_identity")
    for rel in plan["providers"]:
        rec=known[rel];source=p/"source-providers"/"Raft"/rel;target=dest/rel
        need(not target.exists() and e.zip2.fingerprint(source)==(rec[1],rec[2]),"stream_identity")
        os.replace(source,target);need(e.zip2.fingerprint(target)==(rec[1],rec[2]),"export_stream_identity")
    files=set(x.relative_to(dest).as_posix() for x in data.iterdir() if x.is_file())
    need(files==set(rels)|set(plan["providers"]),"exact_export_input_population")
    out.update(status="AUTHENTICATED_FLAGGED_BOUNDED_EXPORT_INPUT",phase="complete",selected_owner_count=len(rels),selected_stream_providers=1,selected_export_input_bytes=sum(known[x][1] for x in files),source_unchanged=True)

def verify(a,out):
    p=a.private.resolve();plan=json.loads((p/"actual-export-plan.json").read_text());gate.source_scope(plan["rows"])
    known=e.zip2.manifest(a.zip2);dest=p/"export-input"
    rels=set(plan["owners"])|set(plan["providers"])
    need({x.relative_to(dest).as_posix() for x in (dest/"Raft_Data").iterdir() if x.is_file()}==rels,"export_input_scope")
    need(all(e.zip2.fingerprint(dest/r)==(known[r][1],known[r][2]) for r in rels),"export_input_drift")
    out["source_unchanged"]=True;out["phase"]="native_export_trace"
    if a.child!="success":
        log=p/"export-private.log";text=log.read_text(errors="replace") if log.is_file() and log.stat().st_size<=64*1024*1024 else ""
        out.update(status="INCONCLUSIVE_FLAGGED_ACTUAL_EXPORT",export_completed=False,private_log_bytes=log.stat().st_size if log.is_file() else 0,tool_exception_categories=dict(Counter(re.findall(r"\b(?:System|AssetRipper)\.[A-Za-z.]+Exception\b",text))),trace_material_present=(p/"w1-private.json").is_file(),trace_renderer_present=(p/"renderer-private.json").is_file())
        return
    out["export_completed"]=True
    w1=json.loads((p/"w1-private.json").read_text());rt=json.loads((p/"renderer-private.json").read_text());b02=json.loads((p/"texture-private.json").read_text())
    need(b02.get("schema_version")==1 and b02.get("export_instance")==w1.get("export_instance")==rt.get("export_instance"),"three_trace_instance")
    out["three_same_export_traces"]=True;out["phase"]="same_export_native_graph"
    q=gate.audit_project(plan["rows"],w1,rt,p/"export-project"/"ExportedProject")
    out.update(q,status="OBSERVED_FLAGGED_BOUNDED_ACTUAL_EXPORT_GRAPH",three_same_export_traces=True,bounded_export_not_full_install=True,source_unchanged=True,export_completed=True)
    need(q["all_native_graphs_exact"],"prior_native_graph_drift");q_graph_before=q
    out["phase"]="same_export_material_closure"
    q=material_closure.audit(dest,plan,w1,b02,p/"export-project"/"ExportedProject",e.resolve_pointer)
    out.update(q,status="OBSERVED_FLAGGED_BOUNDED_EXPORT_MATERIAL_CLOSURE")
    # The unmodified genuine export already passed every selected saved material field.
    need(q["all_serialized_material_values_and_texture_edges_exact"],"prior_material_closure_drift")
    out["phase"]="same_export_mesh_geometry"
    q=mesh_closure.audit(dest,plan,rt,p/"export-project"/"ExportedProject",known)
    need(all(e.zip2.fingerprint(dest/r)==(known[r][1],known[r][2]) for r in rels),"source_rehash_after_mesh_closure")
    out.update(q,status="OBSERVED_FLAGGED_BOUNDED_EXPORT_MESH_CLOSURE",source_unchanged=True)
    need(q["all_actual_export_mesh_geometry_exact"],"prior_mesh_closure_drift")
    out["phase"]="same_export_texture_storage"
    q=texture_closure.audit(dest,plan,b02,p/"export-project"/"ExportedProject",known)
    need(all(e.zip2.fingerprint(dest/r)==(known[r][1],known[r][2]) for r in rels),"source_rehash_after_texture_closure")
    if q["texture_closure_counts"].get("private_array_grid_repaired",0):
        postgraph=gate.audit_project(plan["rows"],w1,rt,p/"export-project"/"ExportedProject")
        postmat=material_closure.audit(dest,plan,w1,b02,p/"export-project"/"ExportedProject",e.resolve_pointer)
        need(postgraph["all_native_graphs_exact"] and postmat["all_serialized_material_values_and_texture_edges_exact"],"array_grid_post_graph_drift")
        q["private_array_grid_graph_and_material_recheck_exact"]=True
    out.update(q,status="OBSERVED_FLAGGED_BOUNDED_EXPORT_TEXTURE_CLOSURE",source_unchanged=True)
    c=q["texture_closure_counts"]
    need(c.get("texture2d_semantic_raw_match",0)+c.get("texture2d_semantic_source_declared_transform_match",0)==48 and c.get("array_top_layers_exact")==2 and (c.get("private_array_grid_repaired")==1 or c.get("array_importer_grid_exact")==1),"prior_texture_semantic_drift")
    out["phase"]="same_export_relative_scene_context"
    q=scene_context.audit(dest,plan,rt,p/"export-project"/"ExportedProject",repair=True)
    out.update(q,status="OBSERVED_FLAGGED_BOUNDED_EXPORT_SCENE_CONTEXT")
    out["phase"]="post_scene_trs_repair"
    post=scene_context.audit(dest,plan,rt,p/"export-project"/"ExportedProject")
    postgraph=gate.audit_project(plan["rows"],w1,rt,p/"export-project"/"ExportedProject")
    need(postgraph==q_graph_before,"scene_repair_graph_drift")
    need(all(e.zip2.fingerprint(dest/r)==(known[r][1],known[r][2]) for r in rels),"source_rehash_after_scene_context")
    out.update(private_scene_post_repair_context=post,private_scene_post_repair_graph_unchanged=True)
    need(post["all_selected_relative_scene_chains_exact"],"scene_repair_postcondition")
    out.update(status="OBSERVED_FLAGGED_PRIVATE_SCENE_TRS_REPAIR",source_unchanged=True)
    out["phase"]="same_export_shader_closure"
    q=shader_closure.audit(dest,plan,w1,p/"export-project"/"ExportedProject")
    need(all(e.zip2.fingerprint(dest/r)==(known[r][1],known[r][2]) for r in rels),"source_rehash_after_shader_closure")
    out.update(q,status="OBSERVED_FLAGGED_BOUNDED_EXPORT_SHADER_CLOSURE",source_unchanged=True)
    out["phase"]="private_diagnostic_shader_candidate"
    project=p/"export-project"/"ExportedProject"
    def verify_links():
        graph=gate.audit_project(plan["rows"],w1,rt,project)
        mat=material_closure.audit(dest,plan,w1,b02,project,e.resolve_pointer)
        return graph==q_graph_before and mat["all_serialized_material_values_and_texture_edges_exact"]
    candidate=shader_candidate.install_private(dest,plan,w1,project,p,q,verify_links)
    need(all(e.zip2.fingerprint(dest/r)==(known[r][1],known[r][2]) for r in rels),"source_rehash_after_shader_candidate")
    out.update(candidate,status="OBSERVED_FLAGGED_PRIVATE_DIAGNOSTIC_SHADER_CANDIDATE",phase="complete",source_unchanged=True)

# Only exact, authored static rejection labels can leave the private gate.
GRAPH_REJECTIONS=frozenset((
    "source_key","source_identity","trace_source_schema","trace_target_schema",
    "trace_target_identity","trace_schema","trace_row_schema","duplicate_selected_trace_source",
    "source_slot_population","source_row_schema","source_renderer_filter_identity",
    "source_material_shader_identity","source_scope_population","same_export_instance",
    "actual_document_population","slot_partition","ambiguous_actual_target_meta",
    "invalid_actual_yaml_header","duplicate_actual_anchor","invalid_actual_mesh_document",
    "actual_typed_yaml_root","prior_native_graph_drift",
    "material_closure_scope","material_closure_instance","material_source_type",
    "texture_source_type","material_source_population","material_texture_trace_identity",
    "keyword_repair_schema","keyword_repair_inactive_schema","keyword_repair_material_root","keyword_repair_lexical_scope",
    "keyword_repair_readback","keyword_repair_nonkeyword_drift","keyword_repair_yaml",
    "keyword_repair_yaml_header","keyword_repair_material_class","keyword_repair_scope",
    "keyword_repair_source","keyword_repair_file","keyword_repair_file_drift",
    "keyword_repair_prior_closure","keyword_repair_graph_drift","source_rehash_after_keyword_repair",
    "prior_material_closure_drift","mesh_closure_scope","mesh_trace_scope","mesh_source_class","mesh_stream_provider","mesh_source_population","mesh_result_partition","source_rehash_after_mesh_closure",
    "prior_mesh_closure_drift","texture_export_trace_scope","texture_export_scope","texture_export_source_class","texture_export_provider","texture_export_source_population","texture_export_source_extent","source_rehash_after_texture_closure",
    "array_grid_edit_scope","array_grid_meta_snapshot","array_grid_readback","array_grid_png_drift","array_grid_post_graph_drift",
    "prior_texture_semantic_drift","scene_trace_scope","scene_source_scope","scene_source_membership","scene_result_partition","source_rehash_after_scene_context",
    "scene_repair_mapping_precondition","scene_repair_document_scope","scene_repair_nonfinite","scene_repair_root","scene_repair_precondition","scene_repair_lexical_scope","scene_repair_unrelated_drift","scene_repair_readback","scene_repair_yaml","scene_repair_class","scene_repair_file","scene_repair_budget","scene_repair_no_change","scene_repair_prewrite_drift","scene_repair_graph_drift","scene_repair_postcondition",
    "shader_closure_scope","shader_closure_trace","shader_closure_importer_identity","shader_closure_physical_target","shader_closure_source_type","shader_source_subshaders","shader_source_passes","shader_source_pass","shader_source_properties","shader_source_name","source_rehash_after_shader_closure",
    "shader_candidate_pass_scope","shader_candidate_identity","shader_candidate_property_scope","shader_candidate_route_scope","shader_candidate_program_scope","shader_candidate_translation","shader_candidate_baseline","shader_candidate_source_scope","shader_candidate_importer","shader_candidate_source_table","shader_candidate_extent","shader_candidate_prewrite_drift","shader_candidate_readback","shader_candidate_graph_drift","source_rehash_after_shader_candidate",
))
def safe_graph_rejection(ex):
    if type(ex) is ValueError and len(ex.args)==1 and type(ex.args[0]) is str and ex.args[0] in GRAPH_REJECTIONS:
        return ex.args[0]
    return "unclassified_graph_rejection"

class Controls(unittest.TestCase):
    def test_safe_graph_rejection(self):
        self.assertEqual(safe_graph_rejection(ValueError("duplicate_selected_trace_source")),"duplicate_selected_trace_source")
        self.assertEqual(safe_graph_rejection(ValueError("private path /data/source")),"unclassified_graph_rejection")
        self.assertEqual(safe_graph_rejection(ValueError("source_key", "private detail")),"unclassified_graph_rejection")
        self.assertEqual(safe_graph_rejection(RuntimeError("source_key")),"unclassified_graph_rejection")
    def test_seed_union(self):
        known={"Raft_Data/"+x:("plain",1,"x") for x in ("level1","sharedassets1.assets","sharedassets2.assets","globalgamemanagers","globalgamemanagers.assets")}
        rows=[{"renderer":("level1",1),"mesh":("sharedassets1.assets",2)}]
        seeds,rels=selected_owner_scope(rows,{("sharedassets2.assets",3)},known)
        self.assertEqual(len(seeds),3);self.assertEqual(len(rels),5)
    def test_external_scope(self):
        q=external_scope({"level1"},{"level1":["level1","archive:/sharedassets1.assets","missing"]},{"Raft_Data/sharedassets1.assets":("plain",1,"x")})
        self.assertFalse(q["full_external_table_closure_verified"]);self.assertEqual(q["distinct_manifest_external_owners_outside_scope"],1)
    def test_budget(self):
        self.assertEqual(budget(10,20,4*1024**3),30)
        with self.assertRaises(ValueError):budget(CAP,1,10*CAP)
        with self.assertRaises(ValueError):budget(10,20,0)
def main():
    parser=argparse.ArgumentParser();parser.add_argument("mode",choices=("inventory","assemble","verify"))
    for k in ("zip2","private","out"):parser.add_argument("--"+k,type=Path,required=True)
    parser.add_argument("--providers",type=Path);parser.add_argument("--child",default="unknown")
    a=parser.parse_args();out=dict(status="INCONCLUSIVE_FLAGGED_ACTUAL_EXPORT",phase="start",production=False,device=False,XAPK=False,original_payload_exported=False,original_identifiers_exported=False)
    try:
        with (a.private/("actual-export-"+a.mode+".log")).open("x") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):{"inventory":inventory,"assemble":assemble,"verify":verify}[a.mode](a,out)
    except Exception as ex:
        out.update(rejection="private_source_or_export_contract",exception_category=type(ex).__name__ if type(ex).__name__ in ("ValueError","KeyError","TypeError","OSError","FileNotFoundError","AssertionError","RuntimeError","MemoryError") else "other")
        if out["phase"] in ("same_export_native_graph","same_export_material_closure","same_export_mesh_geometry","same_export_texture_storage","same_export_relative_scene_context","post_scene_trs_repair","same_export_shader_closure","private_diagnostic_shader_candidate"):out["graph_rejection_code"]=safe_graph_rejection(ex)
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n");print("GT_FLAGGED_ACTUAL_EXPORT_GRAPH "+json.dumps(out,sort_keys=True));return 0 if out["phase"]=="complete" else 2
if __name__=="__main__":raise SystemExit(main())
