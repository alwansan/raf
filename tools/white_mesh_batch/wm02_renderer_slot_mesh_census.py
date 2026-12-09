"""WM02 source-bound MeshRenderer/export material-slot projection.
Census actual source renderer objects and reciprocal local MeshFilter links.
No geometry byte equivalence, hierarchy parity, shader install or rendering.
No new stream acquisitions; only bounded descriptor/source metadata.
"""
import argparse,gc,json,unittest
from collections import Counter,defaultdict
from pathlib import Path
from types import SimpleNamespace
from scripts import gt_verify_original_mesh_export as geo
from tools.gt_original_light_hierarchy.audit import Graph,local,kind,flag
from tools.white_mesh_batch import wm02_keyword_cover as prior
from tools.white_mesh_batch import wm01_cohort_renderer_slot_projection as projection
from tools.white_mesh_batch import wm02_two_provider_resource_contrast as closure

pre=prior.pre;tx=prior.tx;need=prior.need;load=prior.load
fanout=projection.fanout
STATUS="OBSERVED_WM02_RENDERER_SLOT_AND_SOURCE_MESH_LINK_CENSUS"
SLOTS=16718

def history():
    prior.history();closure.history()
    p=load(Path("clients/WHITE_MESH/actual-48306277395.json"));s=p["stage_observation"];q=p["verify_observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"],p["successful_steps"])==
         (48306277395,148311389265,"cf0090fc6549055f72ccf1e7b180883ebe68aa87","success",4,21))
    need(p["cleanup_success"] and s["source_rehash_gate_passed"] and s["wm02_router_exact_source_pairs"]==31 and s["wm02_router_unassigned_cover_extras"]==27 and q["status"]=="OBSERVED_WM02_EXACT_FOUR_PASS_ROUTER")
    need(q["wm02_exact_integrated_shader_admitted"] and q["wm02_exact_serialized_key_passes"]==q["wm02_exact_callback_passes"]==4 and q["wm02_router_totals"]["decoded"]==q["wm02_router_totals"]["exact_io"]==q["wm02_router_totals"]["calibrated_graph"]==31 and q["wm02_router_totals"]["metadata_exact"]==93)
    need(not q["wm02_engine_route_selection_verified"] and not q["wm02_runtime_binding_verified"])
    a=load(Path("clients/WHITE_MESH/actual-48287151820.json"));z=a["observation"]
    need(a["run_id"]==48287151820 and a["conclusion"]=="success" and a["cleanup_success"] and z["wm02_full_texture_closure_verified"] and z["wm02_restored_png_textures"]==41 and z["wm02_augmented_material_closed"]==16 and z["wm02_augmented_closed_source_slots"]==SLOTS)
    return q

def exact_materials(w,rows):
    keys={(21,*k) for k in rows};targets=tx.join.inspect_targets(w,keys);reverse=defaultdict(set)
    for r in w["objects"]:
        if r["class_id"]==21 and r["exportable"]:
            p=tx.traces.row_pointer(r);reverse[p[:2]].add(tx.traces.row_source(r))
    out={}
    for k in rows:
        info,p,_=targets[(21,*k)]
        need(info["classification"]=="exportable_physical_candidate" and p is not None and p[0]==2100000 and str(p[2]) in ("2","3") and reverse[p[:2]]=={k})
        out[k]=(p[0],p[1],str(p[2]))
    need(len(out)==len({v[:2] for v in out.values()})==16)
    return out

def source_scan(source,staged,materials,weights,o):
    census=pre.prior.census
    hits={};mesh_links={};c=Counter();observed=Counter()
    for owner in sorted(staged):
        f=source.file(owner);G=None;c["owners_read"]+=1
        for rid,obj in f.objects.items():
            if obj.type.name!="MeshRenderer":continue
            c["mesh_renderers_scanned"]+=1;need(c["mesh_renderers_scanned"]<=250000)
            try:rd=obj.read_typetree(check_read=False);refs=rd["m_Materials"];need(type(refs) is list and len(refs)<=4096)
            except Exception:c["renderer_schema_unproved"]+=1;continue
            matched=[]
            for i,p in enumerate(refs):
                c["source_material_positions_scanned"]+=1;need(c["source_material_positions_scanned"]<=1000000)
                try:status,k=census.classify_pointer(source,owner,p,staged)
                except Exception:status,k="unresolved",None
                if status=="resolved" and k in materials:matched.append((i,k));observed[k]+=1
            if not matched:continue
            rk=(23,owner,rid);need(rk not in hits)
            hits[rk]=matched;c["source_matching_renderers"]+=1;c["source_matching_slots"]+=len(matched)
            enabled=False
            try:enabled=flag(rd["m_Enabled"])[0] is True
            except Exception:pass
            if enabled:c["source_enabled_matching_renderers"]+=1;c["source_enabled_matching_slots"]+=len(matched)
            if len(refs)==1:c["source_single_material_renderers"]+=1
            try:
                if G is None:G=Graph(list(f.objects.values()))
                G.cache[rid]=rd
                go=local(rd["m_GameObject"],G.table,{("GameObject",1)})
                ids=G.ids(go);need(rid in ids)
                fs=[i for i in ids if kind(G.table[i])==("MeshFilter",33)]
                need(len(fs)==1 and local(G.body(fs[0])["m_GameObject"],G.table,{("GameObject",1)})==go)
                mk=source.resolve(owner,G.body(fs[0])["m_Mesh"])
                need(mk is not None and mk[0] in staged)
                mesh=source.file(mk[0]).objects.get(mk[1]);need(mesh is not None and mesh.type.name=="Mesh")
                mesh_links[rk]=(mk,fs[0],len(refs),enabled)
                c["source_reciprocal_mesh_links"]+=1;c["source_reciprocal_mesh_link_slots"]+=len(matched)
            except Exception:c["source_mesh_link_unproved"]+=1;c["source_mesh_link_unproved_slots"]+=len(matched)
        source.cache.pop(owner,None);del f,G;gc.collect()
    need(observed==Counter({k:n for k,n in weights.items() if n}) and sum(observed.values())==SLOTS)
    need(c["source_matching_slots"]==SLOTS and c["source_matching_renderers"]==len(hits))
    need(c["source_reciprocal_mesh_links"]+c["source_mesh_link_unproved"]==len(hits) and c["source_reciprocal_mesh_link_slots"]+c["source_mesh_link_unproved_slots"]==SLOTS)
    o.update(dict(c),source_renderer_slot_histogram={str(k):v for k,v in sorted(Counter(len(v) for v in hits.values()).items())},
             source_material_slot_weights_descending=sorted(weights.values(),reverse=True))
    return hits,mesh_links

def mesh_descriptor(tree,records,provider):
    vertex=tree["m_VertexData"]["m_VertexCount"];subs=tree["m_SubMeshes"]
    need(type(vertex) is int and vertex>0 and type(subs) is list and 0<len(subs)<=4096)
    need(all(type(s["topology"]) is int and type(s["indexCount"]) is int and s["indexCount"]>=0 for s in subs))
    name,offset,size=geo.source_stream_descriptor(tree["m_StreamData"])
    if size:
        pin=records.get("Raft_Data/"+name)
        need(pin is not None and offset+size<=pin[1])
        state=provider(name,pin)
        need(state in ("verified","absent","invalid"))
        storage="stream_"+state
    else:storage="inline_descriptor"
    return dict(storage=storage,submeshes=len(subs),vertices=vertex,single_triangle_submesh=len(subs)==1 and subs[0]["topology"]==0 and subs[0]["indexCount"]>0),name if size else None

def describe_meshes(source,hits,links,o):
    folder=source.a.original/"Raft_Data";providers={};rows={};missing=set();stats=Counter()
    def provider(n,pin):
        if n not in providers:providers[n]=pre.storage.provider_state(folder,n,pin)
        return providers[n]
    keys=sorted({v[0] for v in links.values()});need(len(keys)<=len(hits))
    for k in keys:
        try:
            tree=source.obj(k,"Mesh").read_typetree(check_read=False)
            row,name=mesh_descriptor(tree,source.records,provider);rows[k]=row
            if row["storage"]=="stream_absent":missing.add(name)
        except Exception:rows[k]={"storage":"descriptor_unproved"}
        stats[rows[k]["storage"]]+=1
    for n,state in providers.items():need(pre.storage.provider_state(folder,n,source.records["Raft_Data/"+n])==state)
    weighted=Counter()
    for k,z in links.items():weighted[rows[z[0]]["storage"]]+=len(hits[k])
    need(sum(stats.values())==len(keys) and sum(weighted.values())==sum(len(hits[k]) for k in links))
    o.update(source_distinct_mesh_identities=len(keys),source_mesh_descriptor_storage_counts=dict(stats),
             source_mesh_descriptor_weighted_slots=dict(weighted),source_missing_mesh_provider_count=len(missing),
             source_missing_mesh_provider_pinned_bytes=sum(source.records["Raft_Data/"+n][1] for n in missing),
             source_mesh_provider_states_rechecked=True)
    return rows

def export_projection(project,t,hits,exact,o):
    out=Counter();groups=defaultdict(dict);source_by_export={};admitted=set()
    rt,_=tx.prior.trace_targets(t,set(hits))
    rev=defaultdict(set)
    for r in t["objects"]:
        try:
            key=(r["class_id"],*tx.prior.graph.identity(r["source"]))
            p=tx.prior.census.export_key(tx.prior.graph.pointer(r["export"]))
            rev[p].add(key)
        except Exception:continue
    for k,slots in hits.items():
        target=rt.get(k)
        if target is None or rev[target]!={k}:
            out["trace_unproved_objects"]+=1;out["trace_unproved_slots"]+=len(slots);continue
        g,fid=target;need(fid not in groups[g] and target not in source_by_export)
        groups[g][fid]=(23,slots);source_by_export[target]=k
    selected,deferred=projection.prioritized_groups(groups)
    for g in deferred:projection.count_gap(out,"budget_deferred",groups[g])
    ix=tx.resources.file_index(project,set(selected));total=0
    for g in selected:
        rows=groups[g]
        try:
            p=ix[g][0];need(p.suffix.lower() in (".unity",".prefab",".asset"))
            size=p.stat().st_size;limit=tx.join.LIMIT if p.suffix.lower()==".unity" else fanout.MAX_FILE
            need(0<size<=limit)
            if size>projection.MAX_TOTAL-total:
                projection.count_gap(out,"budget_deferred",rows);continue
            if size>fanout.MAX_FILE:
                reader,pinned=tx.join.safe_scene_reader(p);need(pinned==size and pinned<=projection.MAX_TOTAL-total)
                raw=reader(p,min(fanout.MAX_FILE,projection.MAX_TOTAL-total))
            else:raw=fanout.snapshot(p,min(fanout.MAX_FILE,projection.MAX_TOTAL-total))
            need(len(raw)==size and len(raw)<=projection.MAX_TOTAL-total);total+=len(raw)
        except Exception:projection.count_gap(out,"file_unproved",rows);continue
        try:measured=projection.read_projection(raw,g,rows,exact)
        except Exception:projection.count_gap(out,"file_unproved",rows);continue
        out["files_read"]+=1
        for fid,(cls,slots) in rows.items():
            if fid not in measured:
                out["document_unproved_objects"]+=1;out["document_unproved_slots"]+=len(slots);continue
            q=measured[fid];out["documents_read"]+=1
            if q["projection_exact"]:
                admitted.add(source_by_export[(g,fid)]);out["projection_exact_objects"]+=1;out["projection_exact_object_slots"]+=len(slots)
            for field in ("exact_slots","mismatched_slots","unproved_material_slots","unexpected_known_cohort_slots","invalid_actual_slots","wrong_cohort_pointer_type_slots"):out[field]+=q[field]
    gaps=("trace_unproved","file_unproved","document_unproved","budget_deferred")
    need(sum(out[x+"_objects"] for x in gaps)+out["documents_read"]==len(hits))
    need(sum(out[x+"_slots"] for x in gaps)+out["exact_slots"]+out["mismatched_slots"]+out["unproved_material_slots"]==SLOTS)
    need(len(admitted)==out["projection_exact_objects"] and total<=projection.MAX_TOTAL)
    fields=("files_read","documents_read","projection_exact_objects","projection_exact_object_slots","exact_slots","mismatched_slots","unproved_material_slots","unexpected_known_cohort_slots","invalid_actual_slots","wrong_cohort_pointer_type_slots")
    o["wm02_export_projection"]=dict({k:out[k] for k in fields},**{k+"_"+s:out[k+"_"+s] for k in gaps for s in ("objects","slots")},target_files=len(groups),selected_files=len(selected),yaml_bytes_read=total)
    return admitted

def candidate_population(hits,links,descriptors,admitted):
    ready=set();pairs=set();mats=set()
    for rk in admitted&links.keys():
        mk,fid,count,enabled=links[rk];d=descriptors[mk]
        if count!=1 or not enabled or not d.get("single_triangle_submesh") or d["storage"] not in ("inline_descriptor","stream_verified"):continue
        need(len(hits[rk])==1 and hits[rk][0][0]==0)
        material=hits[rk][0][1];ready.add(rk);pairs.add((material,mk));mats.add(material)
    return dict(metadata_candidate_renderers=len(ready),metadata_candidate_distinct_material_mesh_pairs=len(pairs),
        metadata_candidate_distinct_materials=len(mats),metadata_candidate_distinct_meshes=len({m for _,m in pairs}),
        candidate_export_filter_mesh_edge_verified=False,candidate_geometry_bytes_exact=False,candidate_hierarchy_exact=False,candidate_runtime_ready=False)

def observe(a,source,project,w,b,t,key,rows,refs,weights,physical,states,trace,baseline,o,*,candidate_hook=None):
    history()
    need(baseline["wm02_selected_materials"]==baseline["wm02_material_saved_values_edges_exact"]==16 and baseline["wm02_source_mesh_renderer_slots"]==SLOTS)
    need(set(rows)==set(refs) and len(rows)==16)
    snap=tx.transfer.inventory(project);folder=source.a.original/"Raft_Data"
    staged={p.name for p in folder.iterdir() if p.is_file() and not p.is_symlink() and "Raft_Data/"+p.name in source.records and not p.name.endswith((".resS",".resource"))}
    exact=exact_materials(w,rows);ww={k:weights[k] for k in rows};need(sum(ww.values())==SLOTS)
    o["phase"]="wm02_source_ordered_renderer_and_mesh_links"
    hits,links=source_scan(source,staged,set(rows),ww,o)
    o["phase"]="wm02_source_mesh_descriptor_census"
    descriptors=describe_meshes(source,hits,links,o)
    o["phase"]="wm02_exact_export_slot_projection"
    admitted=export_projection(project,t,hits,exact,o)
    o["wm02_metadata_candidate_population"]=candidate_population(hits,links,descriptors,admitted)
    if candidate_hook is not None:
        candidate_hook(source,project,w,t,hits,links,descriptors,admitted,exact,o)
    need(tx.transfer.inventory(project)==snap)
    o.update(wm02_projection_measurement_complete=True,wm02_source_material_trace_exact=16,wm02_cohort_slot_projection_only=True,
             wm02_full_renderer_order_verified=False,wm02_new_provider_acquired=False,wm02_mesh_payload_parity_verified=False,
             wm02_candidate_shader_installed=False,wm02_geometry_or_visual_repair_verified=False)

def main(*,candidate_hook=None,status=STATUS,marker="WM02_RENDERER_SLOT_MESH_CENSUS"):
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",run_id=a.run_id,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False,white_mesh_repair_verified=False)
    old=tx.identity_plan;captured={};extra={};base_extra={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen)
        def audit(*args):return pre.inspect(*args,extra=base_extra,contrast_hook=lambda *xs:observe(a,*xs,extra,candidate_hook=candidate_hook))
        captured.update(pre.prior.census.observe(src,chosen,o,audit));o["phase"]="inherited_source_rehash";return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and captured["wm02_inventory_exact"] and extra["wm02_projection_measurement_complete"])
        o.update(captured);o.update(extra);o.update(status=status,phase="complete",source_rehash_gate_passed=True)
    except Exception as e:o.update(base_extra);o.update(extra);o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print(marker+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]==status else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_projection_requires_exact_position_and_kind(self):
        a,b=("a",1),("a",2);g,h="1"*32,"2"*32
        refs={a:(2100000,g,"2"),b:(2100000,h,"2")}
        p=lambda x,kind="2":dict(fileID="2100000",guid=x,type=kind)
        self.assertTrue(projection.project_slots([p(g),p(h)],[(0,a),(1,b)],refs,"3"*32)["projection_exact"])
        self.assertFalse(projection.project_slots([p(h),p(g)],[(0,a),(1,b)],refs,"3"*32)["projection_exact"])
        self.assertFalse(projection.project_slots([p(g,"3"),p(h)],[(0,a),(1,b)],refs,"3"*32)["projection_exact"])
    def test_mesh_extent_and_descriptor_only(self):
        tree=dict(m_VertexData=dict(m_VertexCount=3),m_SubMeshes=[dict(topology=0,indexCount=3)],m_StreamData=dict(path="a.resS",offset=2,size=5))
        q,n=mesh_descriptor(tree,{"Raft_Data/a.resS":(None,7,"pin")},lambda n,p:"absent")
        self.assertEqual((q["storage"],q["single_triangle_submesh"],n),("stream_absent",True,"a.resS"))
        with self.assertRaises(ValueError):mesh_descriptor(tree,{"Raft_Data/a.resS":(None,6,"pin")},lambda n,p:"verified")
    def test_candidate_requires_projection_and_single_slot(self):
        hits={i:[(0,"m")] for i in (1,2,3,4)}
        links={1:("a",1,1,True),2:("a",2,2,True),3:("b",3,1,True),4:("a",4,1,True)}
        desc={"a":dict(storage="inline_descriptor",single_triangle_submesh=True),"b":dict(storage="stream_absent",single_triangle_submesh=True)}
        q=candidate_population(hits,links,desc,{1,2,3})
        self.assertEqual((q["metadata_candidate_renderers"],q["metadata_candidate_distinct_material_mesh_pairs"]),(1,1));self.assertFalse(q["candidate_runtime_ready"])
if __name__=="__main__":raise SystemExit(main())
