"""Measure breadth of the two source-bound restored shaders, without name matching.

Reuses the bounded, authenticated exporter for the already proven anchor.
Separates source scene counts from physical export coverage and actionable
same-instance traced graphs. No claim that all source consumers are repaired.
"""
import argparse,contextlib,gc,json,tempfile,unittest
import yaml
from collections import Counter,defaultdict
from pathlib import Path
from tools.white_mesh_batch import wm01_slot0_source_scene as prior
from tools.white_mesh_batch import wm01_scene_shader_transaction as tx
from tools.white_mesh_batch import wm01_scene_export_join as join
from tools.white_mesh_batch import all_owner_census as owners
from tools.white_mesh_batch import wm01_direct_multi_closure as closure
from tools.white_mesh_batch import renderer_census as census
from tools.gt_top_original_renderer import probe as graph
from tools.gt_top_resource_closure import probe as resources
from tools.gt_distinct_rank_candidate import audit as candidate
from tools.gt_rank2_b46_provenance import audit as traces
from tools.gt_active_dummy_graphs import audit as active
from tools.gt_original_light_hierarchy.audit import Graph,kind,local
from tools.gt_shader_fanout import audit as fanout
from scripts.w1_probe_original_shader_links import resolve_pointer
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from scripts.gt_zip2_payloads import fingerprint
need=tx.need;load=tx.load
def history():
    prior.history()
    a=load(Path("clients/WHITE_MESH/actual-47539455693.json"));q=a["observation"]
    need(a["run_id"]==47539455693 and a["job_id"]==145734207022 and a["head_sha"]=="958abc293e1b331fcfe1187f25d8b78ff4130e5f" and a["conclusion"]=="success")
    need(q["status"]=="OBSERVED_EXACT_TWO_SHADER_SOURCE_CONSUMER_CENSUS" and q["material_identity_counts"]==[5,674] and q["typed_saved_texture_schema_counts"]==[5,674] and q["source_owners_rehashed"] is True and q["actual_export_scope_verified"] is False)
    a=load(Path("clients/WHITE_MESH/actual-47535725718.json"));q=a["observation"];b=a["bundle_verify"]
    need(a["run_id"]==47535725718 and a["job_id"]==145722556380 and a["head_sha"]=="e12caf5039a2975ef83f2c222e29078e08e1c369" and a["conclusion"]=="success")
    need(q["status"]=="OBSERVED_TRACED_SLOT0_SOURCE_ANDROID_RASTER_ABA" and q["slot0_exact_white_reduction_by_view"]==[230,233] and q["full_exact_white_reduction_by_view"]==[215,217] and q["slot12_isolated_frames_unchanged"] is True and q["all_masks_repeat_and_rollback_exact"] is True and q["private_raster_frames_exact"]==108 and q["clean_exit"] is True)
    need(b["slot0_all33_routes_verified"] is True and b["slot12_candidate_catalog_all_arms_exact"] is True and b["slot0_original_meta_and_material_identity_preserved"] is True and q["game_runtime"] is False)
def source_scope(paths,shader_keys,original_materials,out):
    import UnityPy
    mats={};errors=Counter();counts=Counter();scene_counts=[Counter(),Counter()];resource_counts=[Counter(),Counter()]
    for n,p in sorted(paths.items()):
        f=UnityPy.load(str(p)).file;ext=[x.path for x in f.externals]
        for pid,o in f.objects.items():
            if o.type.name!="Material":continue
            counts["material_objects"]+=1
            try:
                t=o.read_typetree(check_read=False);s=resolve_pointer(n,ext,t["m_Shader"])
                if s not in shader_keys:continue
                k=(n,pid);need(k not in mats)
                slots=normalize_texenvs(t["m_SavedProperties"]["m_TexEnvs"])
                texture_keys=set()
                for (fid,pid2),uv in slots.values():
                    if pid2:texture_keys.add(resolve_pointer(n,ext,dict(m_FileID=fid,m_PathID=pid2)))
                    else:need(fid==0)
                need(None not in texture_keys)
                mats[k]=dict(shader=shader_keys.index(s),tree=t,slots=slots,textures=texture_keys,externals=ext)
            except Exception:errors["material_schema_or_pointer_unproved"]+=1
        del f;gc.collect()
    need({k for k,m in mats.items() if m["shader"]==0}==original_materials and [sum(m['shader']==i for m in mats.values()) for i in range(2)]==[5,674])
    out.update(source_material_objects_scanned=counts["material_objects"],source_material_scan_unproved=dict(errors),source_materials_by_shader=[sum(m["shader"]==i for m in mats.values()) for i in range(2)])
    rows=[];source_groups=[set(),set()];scene_owners=[set(),set()];used=[set(),set()]
    for n,p in sorted(paths.items()):
        f=UnityPy.load(str(p)).file;ext=[x.path for x in f.externals];g=None;is_scene=n in owners.SCENES
        resolve=lambda v:resolve_pointer(n,ext,v)
        for rid,obj in f.objects.items():
            cls=obj.type.name
            if cls not in owners.RENDERERS:continue
            try:
                d=obj.read_typetree(check_read=False);refs=[resolve(x) for x in d["m_Materials"]]
            except Exception:errors["renderer_material_schema_or_pointer_unproved"]+=1;continue
            hit=[(j,k,mats[k]["shader"]) for j,k in enumerate(refs) if k in mats]
            if not hit:continue
            if g is None:g=Graph(list(f.objects.values()))
            state,go=active.context(g,rid)
            for i in set(z for _,_,z in hit):
                c=(scene_counts if is_scene else resource_counts)[i]
                these=[(j,k) for j,k,z in hit if z==i]
                c["matching_renderers"]+=1;c["matching_slots"]+=len(these);c["state_"+state]+=1;c["class_"+cls]+=1
                if state=="active":
                    c["active_slots"]+=len(these)
                    if is_scene:scene_owners[i].add(n);used[i].update(k for _,k in these)
            if not is_scene or state!="active" or cls!="MeshRenderer":continue
            try:
                fs=[x for x in g.ids(go) if kind(g.table[x])==("MeshFilter",33)]
                need(len(fs)==1 and local(g.body(fs[0])["m_GameObject"],g.table,{("GameObject",1)})==go)
                mesh=resolve(g.body(fs[0])["m_Mesh"]);need(mesh is not None and mesh[0] in paths)
            except Exception:
                for i in set(z for _,_,z in hit):scene_counts[i]["active_mesh_graph_unproved"]+=1
                continue
            need(len(rows)<45000)
            rows.append(dict(scene=n,renderer=rid,filter=fs[0],mesh=mesh,refs=refs,hits=hit))
            for j,k,i in hit:
                scene_counts[i]["admitted_active_mesh_slots"]+=1;source_groups[i].add((k,mesh))
        del g,f;gc.collect()
    for i in range(2):
        scene_counts[i]["distinct_active_scene_owners"]=len(scene_owners[i]);scene_counts[i]["distinct_active_materials"]=len(used[i]);scene_counts[i]["distinct_admitted_material_mesh_pairs"]=len(source_groups[i])
    out.update(source_scene_counts_by_shader=[dict(c) for c in scene_counts],source_resource_owner_counts_by_shader=[dict(c) for c in resource_counts],source_scope_scan_unproved=dict(errors),source_scope_scene_owners_scanned=40,source_scope_resource_owners_scanned=42)
    return mats,rows
def trace_targets(t,keys):
    hits=defaultdict(list)
    for r in t["objects"]:
        k=(r["class_id"],*graph.identity(r["source"]))
        if k in keys:hits[k].append(r)
    result={};stats=Counter()
    for k in keys:
        rows=hits[k]
        if len(rows)!=1:stats["missing" if not rows else "ambiguous"]+=1;continue
        try:result[k]=census.export_key(graph.pointer(rows[0]["export"]));stats["unique_physical"]+=1
        except Exception:stats["nonphysical_or_invalid"]+=1
    counts=Counter(result.values());result={k:v for k,v in result.items() if counts[v]==1}
    stats["alias_rejected"]=sum(n for n in counts.values() if n>1)
    return result,dict(stats)
def material_gate(s,exp,typed,owner,guid,trace,ix):
    def resolve(n,p):
        need(n==owner)
        return resolve_pointer(n,s["externals"],p)
    m=join.material_measure(s["tree"],exp,typed,owner,guid,resolve,trace,ix)
    c=m["slot_counts"];n=len(s["slots"])
    good=c.get("missing_slots",0)==c.get("extra_slots",0)==0 and c.get("uv_exact",0)==n and c.get("null_exact",0)+c.get("nonnull_pointer_uv_physical_exact",0)==n and m["saved_keywords_exact"] and all(x=="MATCH" for x in m["numeric_container_status"].values())
    return good,m
def choose_samples(rows,limit=12):
    """Prefer new materials and meshes, and avoid repeating the same graph."""
    need(1<=limit<=12)
    selected=[];used=set();graphs=set()
    for shader in (1,0):
        ms=set();meshes=set()
        candidates=[r for r in rows if any(i==shader for _,_,i in r["hits"])]
        for _ in range(limit):
            available=[r for r in candidates if (r["scene"],r["renderer"]) not in used and (tuple(r["refs"]),r["mesh"]) not in graphs]
            if not available:break
            def score(r):
                return (-len({k for _,k,i in r["hits"] if i==shader}-ms),-(r["mesh"] not in meshes),len(r["refs"]),r["scene"],r["renderer"])
            r=min(available,key=score);selected.append(r)
            used.add((r["scene"],r["renderer"]));graphs.add((tuple(r["refs"]),r["mesh"]))
            ms.update(k for _,k,i in r["hits"] if i==shader);meshes.add(r["mesh"])
    return selected

def bounded_sample(mats,rs,t,anchor,out):
    eligible=[r for r in rs if 0<len(r["refs"])<=8 and all(k is not None and k in mats for k in r["refs"]) and (r["scene"],r["renderer"])!=anchor]
    keys={(cl,r["scene"],r[n]) for r in eligible for cl,n in ((23,"renderer"),(33,"filter"))}|{(43,*r["mesh"]) for r in eligible}
    rt,stats=trace_targets(t,keys)
    src=[set(),set()];trace=[set(),set()];physical=[]
    for r in eligible:
        for _,k,i in r["hits"]:src[i].add((k,r["mesh"]))
        rr=rt.get((23,r["scene"],r["renderer"]));ff=rt.get((33,r["scene"],r["filter"]));mm=rt.get((43,*r["mesh"]))
        if rr is None or ff is None or mm is None or rr[0]!=ff[0]:continue
        physical.append(r)
        for _,k,i in r["hits"]:trace[i].add((k,r["mesh"]))
    selected=choose_samples(physical);kept={k for r in selected for k in r["refs"]}
    out.update(source_eligible_nonanchor_pairs_by_shader=[len(x) for x in src],physical_trace_nonanchor_pairs_by_shader=[len(x) for x in trace],whole_eligible_trace_counts=stats,bounded_selected_renderers=len(selected),bounded_selected_materials=len(kept),bounded_selected_renderers_by_shader=[sum(any(i==j for _,_,i in r["hits"]) for r in selected) for j in range(2)],bounded_selection_excludes_anchor=True,bounded_selection_limit_per_shader=12)
    return {k:mats[k] for k in kept},selected

def classify(project,root,paths,rows,materials,shader,material_keys,ix,traced,shaders,out):
    need(shaders[0]==shader and shaders[1]==shaders[2]!=shader)
    keys=[shaders[0],shaders[1]];mats,rs=source_scope(paths,keys,materials,out)
    w=traces.load(root/"w1.json");t=traces.load(root/"renderer.json")
    need(w["export_instance"]==t["export_instance"] and w["schema_version"]==t["schema_version"]==1)
    anchor=closure.select_multi(rows,materials)
    out["phase"]="bounded_nonanchor_physical_selection"
    mats,rs=bounded_sample(mats,rs,t,(anchor["scene"],anchor["renderer"]),out)
    out["phase"]="bounded_physical_material_and_renderer_verification"
    mk={(21,*k) for k in mats};sk={(48,*k) for k in keys}
    a=join.inspect_targets(w,mk|sk)
    # Include all ordered material keys for active matched graphs, including
    # unrelated materials, solely to verify original ordered renderer links.
    allkeys={(21,*k) for r in rs for k in r["refs"] if k is not None}
    allmat=join.inspect_targets(w,allkeys|mk|sk)
    tex=join.physical_texture_trace(w,{(28,*k) for m in mats.values() for k in m["textures"]})
    rk={(cl,r["scene"],r[n]) for r in rs for cl,n in ((23,"renderer"),(33,"filter"))}|{(43,*r["mesh"]) for r in rs}
    rt,stats=trace_targets(t,rk);out["same_export_renderer_mesh_trace_counts"]=stats
    targets={}
    for k,(q,p,_) in allmat.items():
        if q["classification"]=="exportable_physical_candidate":
            targets[k]=census.export_key(p)
    ix=resources.file_index(project,{x[0] for x in rt.values()}|{x[0] for x in targets.values()}|{x[1] for x in tex.values()})
    classes=[Counter(),Counter()];mat_ok=set();mat_details=[]
    for k,s in mats.items():
        i=s["shader"];q,p,r=a[(21,*k)];classes[i][q["classification"]]+=1
        x=targets.get((21,*k));sp=a[(48,*keys[i])][1]
        if x is None or x[0] not in ix or sp is None:continue
        try:
            need(r is not None and graph.identity(r["shader_source"])==keys[i] and graph.pointer(r["shader_export"])==sp)
            body=resources.document(ix[x[0]][0],x[1],21)
            doc=yaml.load(body,Loader=fanout.UniqueLoader)["Material"];typed=candidate.typed_material(body)
            typ=join.compare_pointer(doc["m_Shader"],x[0],sp)
            need(typ in ("exact_engine_reference","exact_physical_reference"))
            classes[i]["actual_material_shader_edge_exact"]+=1
            ok,measurement=material_gate(s,doc,typed,k[0],x[0],tex,ix)
            mat_details.append(dict(shader=i,slots=len(s["slots"]),texture_targets=len(s["textures"]),shader_edge=typ,material_values_exact=ok,slot_counts=measurement["slot_counts"]))
            if ok:mat_ok.add(k);classes[i]["material_saved_values_and_texture_edges_exact"]+=1
        except Exception:classes[i]["physical_material_measurement_unproved"]+=1
    out["same_export_material_counts_by_shader"]=[dict(x) for x in classes]
    out["same_export_anonymous_material_rows"]=sorted(mat_details,key=lambda x:json.dumps(x,sort_keys=True))
    out["same_export_shader_target_classes"]=[a[(48,*k)][0]["classification"] for k in keys]
    # Read only actual traced renderer/filter YAML with complete scene file
    # byte commitments, no partial scan or raised global size cap.
    want=defaultdict(set);readers={};scene_bytes=0
    for r in rs:
        for cl,n in ((23,"renderer"),(33,"filter")):
            x=rt.get((cl,r["scene"],r[n]))
            if x is None or x[0] not in ix:continue
            p=ix[x[0]][0]
            if p.suffix!=".unity" or p.stat().st_size>join.LIMIT:continue
            if p.absolute() not in readers:
                reader,size=join.safe_scene_reader(p);scene_bytes+=size;readers[p.absolute()]=reader
            want[x[0]].add(x[1])
    need(scene_bytes<=1024**3)
    def read(p,limit):
        need(p.absolute() in readers);return readers[p.absolute()](p,limit)
    docs=graph.actual_docs(project,want,scene_snapshot=read)
    out.update(same_export_scene_documents_read=len(docs),same_export_full_scene_bytes_read=scene_bytes,same_export_full_scene_files_read=len(readers))
    populations=[Counter(),Counter()];eligible=[set(),set()]
    for r in rs:
        rr=rt.get((23,r["scene"],r["renderer"]));ff=rt.get((33,r["scene"],r["filter"]));mm=rt.get((43,*r["mesh"]))
        hit=[(j,k,i) for j,k,i in r["hits"]]
        ids=set(i for _,_,i in hit)
        for i in ids:populations[i]["source_graph_candidates"]+=1
        if rr is None or ff is None or mm is None or rr[0]!=ff[0] or rr not in docs or ff not in docs or mm[0] not in ix:
            for i in ids:populations[i]["no_complete_same_export_trace_or_document"]+=1
            continue
        try:
            rd,fd=docs[rr],docs[ff];need(rd[0]==23 and fd[0]==33 and join.cohort.scene_enabled(rd[1]["m_Enabled"]))
            need(graph.actual_key(rd[1]["m_GameObject"],rr[0])==graph.actual_key(fd[1]["m_GameObject"],ff[0]) and graph.actual_key(fd[1]["m_Mesh"],ff[0])==mm)
            ps=rd[1]["m_Materials"];need(len(ps)==len(r["refs"]))
            for j,k in enumerate(r["refs"]):
                if k is None:need(fanout.pointer(ps[j],rr[0])==("null",None))
                else:need(join.compare_pointer(ps[j],rr[0],allmat[(21,*k)][1]) in ("exact_physical_reference","exact_engine_reference"))
        except Exception:
            for i in ids:populations[i]["same_export_graph_unproved"]+=1
            continue
        for i in ids:populations[i]["same_export_ordered_renderer_filter_mesh_graph_exact"]+=1
        for j,k,i in hit:
            if k in mat_ok and all(x is None or x in mats and x in mat_ok for x in r["refs"]):
                eligible[i].add((k,r["mesh"]));populations[i]["all_renderer_materials_in_admitted_two_shader_scope_slots"]+=1
    out.update(same_export_graph_populations_by_shader=[dict(x) for x in populations],same_export_distinct_material_mesh_pairs_by_shader=[len(x) for x in eligible],
        next_bounded_sample_pairs_available=sum(len(x) for x in eligible),scope_export_only_not_game=True,source_pixels_for_all_scope_textures_verified=False,all_scope_mesh_geometry_verified=False)
def main():
    p=argparse.ArgumentParser()
    for n in ("manifest","tool","out"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",original_payload_exported=False,game_runtime=False,white_mesh_repair_verified=False,production_modified=False,XAPK=False)
    try:
        history();cfg=tx.config(a.manifest,a.out,a.run_id,tool=a.tool)
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
            private={}
            def hook(*args):
                join.capture(*args[:-1],o,transaction_hook=classify)
            tx.domain.direct.run(cfg,private,multi_geometry_hook=hook)
            need(private["source_owners_rehashed"] is True and o["final_export_input_rehashed"] is True and o["source_scope_scene_owners_scanned"]==40 and o["source_scope_resource_owners_scanned"]==42)
        o.update(status="OBSERVED_BOUNDED_NONANCHOR_EXPORT_SCOPE",phase="complete",source_owners_rehashed=True)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_RESTORED_SHADER_BOUNDED_SCOPE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith("OBSERVED_") else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_selection_distinct_pairs_and_diversity(self):
        def row(r,m,mesh):
            k=("a",m);return dict(scene="level0",renderer=r,mesh=("a",mesh),refs=[k],hits=[(0,k,1)])
        rows=[row(1,1,1),row(2,1,1),row(3,1,2),row(4,2,3)]
        self.assertEqual([r["renderer"] for r in choose_samples(rows,2)],[1,4])
        self.assertEqual(choose_samples([],2),[])
    def test_empty_trace(self):
        r,c=trace_targets({"objects":[]},{(23,"level0",1)})
        self.assertEqual(r,{});self.assertEqual(c,{"missing":1,"alias_rejected":0})
if __name__=="__main__":raise SystemExit(main())
