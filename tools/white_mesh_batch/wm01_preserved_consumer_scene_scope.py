"""Bounded original fifth renderer graph/mesh/material/texture readiness.

Only authenticated owners and stream providers already staged by the existing
four-cohort export are read. No new provider acquisition, no material edits,
no shader construction, no candidate installation, no scene/game execution.
"""
import argparse,functools,json,unittest
from pathlib import Path
from collections import Counter
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_astc_normal_export_transaction as tx
from tools.white_mesh_batch import wm01_preserved_consumer_source_bridge as bridge
from tools.white_mesh_batch import wm01_preserved_consumer_stage_gap as gap
from tools.white_mesh_batch import wm01_astc_scene_join as scene
from tools.white_mesh_batch import wm01_scene_export_hierarchy as hier
from tools.white_mesh_batch import wm01_first_cohort_native_normal_stage as first
from tools.gt_original_light_hierarchy.audit import Graph,local,kind,flag
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from scripts.gt_zip2_payloads import fingerprint

need=tx.need;load=tx.load;graph=bridge.graph;resources=tx.resources

def history():
    gap.history()
    p=load(Path("clients/WHITE_MESH/actual-47994788610.json"));q=p["observation"]
    need(p["conclusion"]=="success" and q["renderer"]["matching_mesh_renderer_export_exact"]==q["renderer"]["matching_mesh_renderer_export_slots_exact"]==3 and q["renderer"]["matching_mesh_renderer_export_unproved"]==0 and q["inventory_unchanged"])
    p=load(Path("clients/WHITE_MESH/actual-47998745875.json"));q=p["observation"]
    need(p["conclusion"]=="success" and q["status"]=="OBSERVED_FIFTH_AFFECTED_PASS_UNITY_IMPORT" and q["diagnostic_exact_io_pairs"]==40 and q["original_exact_io_pairs"]==200)
    need(q["full_seven_pass_candidate_verified"] is q["preserved_consumer_admitted_for_repair"] is False)

def staged_stream(source,name):
    # Do not call Source.stream: it may stage new private providers.
    need(type(name) is str and Path(name).name==name and name.endswith((".resS",".resource")))
    rec=source.records.get("Raft_Data/"+name);need(rec is not None and rec[1]>0)
    folders=[source.a.original/"Raft_Data"]
    if getattr(source,"extra",None) is not None:folders.append(source.extra/"Raft"/"Raft_Data")
    for folder in folders:
        p=folder/name
        if p.is_file() and not p.is_symlink() and fingerprint(p)==(rec[1],rec[2]):return folder
    raise ValueError("provider_not_already_staged")

def ordered_edges(refs,actual,owner,targets):
    if len(refs)!=len(actual):return False
    for k,p in zip(refs,actual,strict=True):
        if k is None:
            if tx.fanout.pointer(p,owner)!=("null",None):return False
        else:
            if k not in targets:return False
            if tx.join.compare_pointer(p,owner,targets[k]) not in ("exact_physical_reference","exact_engine_reference"):return False
    return True

def material_scope(source,key,export_ptr,w,b,project):
    tree=source.obj(key,"Material").read_typetree(check_read=False)
    slots=normalize_texenvs(tree["m_SavedProperties"]["m_TexEnvs"])
    keys={source.resolve(key[0],dict(m_FileID=f,m_PathID=p)) for (f,p),_ in slots.values() if p}
    need(None not in keys and 0<len(keys)<=24)
    tex=tx.join.physical_texture_trace(w,{(28,*k) for k in keys})
    by_ptr,_,_=tx.traces.trace_indexes(w,b)
    trace={k:p for k,p in tex.items() if len([r for r in by_ptr.get((p[0],p[1],int(p[2])),[]) if tx.traces.row_source(r)==k[1:]])==1}
    # Exact W1/B02 same-instance trace is separately required for every target.
    trace={k:p for k,p in trace.items() if len([r for r in b["objects"] if tx.traces.row_pointer(r)==(p[0],p[1],int(p[2])) and tx.traces.row_source(r)==k[1:]])==1}
    fid,g,k=export_ptr;ix=resources.file_index(project,{g}|{p[1] for p in trace.values()})
    need(g in ix)
    body=resources.document(ix[g][0],fid,21)
    exp=scene.raw_document(body,"Material");typed=tx.candidate.typed_material(body)
    measure=tx.join.material_measure(tree,exp,typed,key[0],g,source.resolve,trace,ix)
    counts=measure["slot_counts"]
    exact=counts.get("missing_slots",0)==counts.get("extra_slots",0)==0 and counts.get("uv_exact",0)==len(slots) and counts.get("null_exact",0)+counts.get("nonnull_pointer_uv_physical_exact",0)==len(slots) and measure["saved_keywords_exact"] and all(x=="MATCH" for x in measure["numeric_container_status"].values())
    texture_status=Counter();missing=set()
    for t in sorted(keys):
        stage="source_texture"
        try:
            p=trace.get((28,*t))
            if p is None or p[1] not in ix:texture_status["trace_or_meta_missing"]+=1;continue
            z=source.obj(t,"Texture2D").read_typetree(check_read=False)
            st=z.get("m_StreamData") or {};size=st.get("size",0)
            if size:
                stage="stream_provider";n=Path(st["path"].replace(chr(92),"/")).name
                try:staged_stream(source,n)
                except Exception:missing.add(n);texture_status["provider_not_already_staged"]+=1;continue
            stage="top_pixels";f,g,k=p
            r=resources.texture_check(source,t,ix[g][0],ix[g][1],f,int(k),semantic_observation=True)
            m=r["source_declared_export_semantics"]["status"]
            texture_status[m if m in ("RAW_MATCH","SOURCE_DECLARED_UNPACK_MATCH","RAW_MISMATCH_TRANSFORM_NOT_ADMITTED","SOURCE_DECLARED_UNPACK_MISMATCH","UNPROVEN") else "other"]+=1
        except Exception:texture_status[stage+"_unproved"]+=1
    return dict(texture_slots=len(slots),distinct_nonnull_textures=len(keys),same_instance_texture_traces=len(trace),material_saved_values_and_texture_edges_exact=exact,material_measurement=measure,texture_top_status=dict(texture_status),texture_top_exact=texture_status["RAW_MATCH"]+texture_status["SOURCE_DECLARED_UNPACK_MATCH"],texture_missing_provider_count=len(missing),texture_missing_pinned_provider_bytes=sum(source.records.get("Raft_Data/"+n,(None,0))[1] for n in missing))

def renderer_scope(source,t,key,project,matches,rt,export_ptr,w,b,*,hierarchy_hook=None,packet_hook=None,mesh_hook=None,expected_count=3):
    need(1<=expected_count<=3)
    base=gap.inspect(project,matches,rt,export_ptr,expected_count=expected_count)
    need(base["matching_mesh_renderer_export_exact"]==expected_count)
    rows=[];graphs={};scenes={};providers=set()
    for rk,slots in matches:
        q=dict(phase="source_graph",renderer_material_edge_exact=True,ordered_material_edges_exact=False,mesh_geometry_exact=False,hierarchy_exact=False,reduced_scene_closed=False)
        try:
            _,owner,rid=rk
            if owner not in graphs:graphs[owner]=Graph(list(source.file(owner).objects.values()))
            G=graphs[owner];rd=G.body(rid)
            go=local(rd["m_GameObject"],G.table,{("GameObject",1)})
            need(rid in G.ids(go))
            fs=[i for i in G.ids(go) if kind(G.table[i])==("MeshFilter",33)]
            need(len(fs)==1 and local(G.body(fs[0])["m_GameObject"],G.table,{("GameObject",1)})==go)
            fid=fs[0];mk=source.resolve(owner,G.body(fid)["m_Mesh"]);need(mk is not None)
            refs=[source.resolve(owner,p) for p in rd["m_Materials"]];need(0<len(refs)<=64 and [i for i,k in enumerate(refs) if k==key]==slots)
            q.update(source_graph_exact=True,material_slots=len(refs),single_material_slot=len(refs)==1,source_renderer_enabled=flag(rd["m_Enabled"])[0] is True)
            q["phase"]="same_export_filter_mesh_trace"
            ext,stats=tx.prior.trace_targets(t,{rk,(33,owner,fid),(43,*mk)})
            need(len(ext)==3 and ext[rk]==rt[rk])
            rr,ff,mm=(ext[k] for k in (rk,(33,owner,fid),(43,*mk)));need(rr[0]==ff[0])
            all_mats=tx.join.inspect_targets(w,{(21,*k) for k in refs if k is not None})
            matptr={k[1:]:v[1] for k,v in all_mats.items() if v[1] is not None and v[0]["classification"] in ("exportable_physical_candidate","engine_redirect")}
            ix=resources.file_index(project,{rr[0],mm[0]}|{p[1] for p in matptr.values() if p[2]!="0"})
            need(rr[0] in ix and mm[0] in ix)
            q["phase"]="export_document_graph"
            if rr[0] not in scenes:
                p=ix[rr[0]][0];reader,_=tx.join.safe_scene_reader(p);scenes[rr[0]]=hier.SceneDocs(reader(p,tx.join.LIMIT))
            d=scenes[rr[0]];er=scene.scene_edge_doc(d,rr[1],23);ef=scene.scene_edge_doc(d,ff[1],33)
            ego=graph.actual_key(er["m_GameObject"],rr[0]);need(ego[0]==rr[0] and ego==graph.actual_key(ef["m_GameObject"],ff[0]) and graph.actual_key(ef["m_Mesh"],ff[0])==mm)
            q.update(export_renderer_filter_mesh_edges_exact=True,export_renderer_enabled=tx.join.cohort.scene_enabled(er["m_Enabled"]))
            need(ordered_edges(refs,er["m_Materials"],rr[0],matptr));q["ordered_material_edges_exact"]=True
            q["phase"]="mesh_geometry"
            try:
                tree=source.obj(mk,"Mesh").read_typetree(check_read=False)
                name,_,size=resources.mesh.source_stream_descriptor(tree["m_StreamData"])
                if mesh_hook is not None:mesh_hook(q,mk,name,size,None)
                if size:
                    try:staged_stream(source,name)
                    except Exception:providers.add(name);raise ValueError("provider_not_already_staged")
                m=resources.mesh_check(source,mk,ix[mm[0]][0],mm[1])
                if mesh_hook is not None:mesh_hook(q,mk,name,size,m)
                q.update(mesh_geometry_fields=m["geometry_fields"],mesh_geometry_matched=m["matched_geometry_fields"],mesh_geometry_exact=m["status"]=="MATCH" and m["geometry_fields"]==m["matched_geometry_fields"],source_submeshes=m["source_submesh_count"],source_vertices=m["source_vertex_count"])
            except Exception as e:q["mesh_geometry_issue"]="provider_not_already_staged" if str(e)=="provider_not_already_staged" else type(e).__name__
            q["phase"]="hierarchy_and_reduction"
            try:
                orig=first.source_sample_chain(G,rid,fid);depth=len(orig["chain"])
                raw,h,external=scene.reduced(d,ego[1],rr[1],ff[1],depth);c=hier.compare(orig,h)
                if hierarchy_hook is not None:hierarchy_hook(G,go,d,ego[1],owner,rr[0],t,orig,h,c)
                q.update(source_chain_depth=depth,hierarchy_exact=c["exported_world_transform_verified"],local_trs_vectors_exact=c["local_trs_vectors_exact"],local_trs_vectors_expected=c["local_trs_vectors_expected"])
                expected={mm}|{tx.prior.census.export_key(p) for p in matptr.values() if p[2]!="0"}
                actual={v[:2] for v in external}
                q.update(reduced_document_count=2*depth+2,reduced_external_targets=len(actual),unexpected_external_targets=len(actual-expected),reduced_scene_closed=actual==expected and all(v[2] in (2,3) for v in external))
                if packet_hook is not None:packet_hook(q,orig,h,c,raw,ego,rr,ff,mm,ix,matptr,key,project)
            except Exception as e:q["hierarchy_reduction_issue"]=type(e).__name__
            q["phase"]="complete"
        except Exception as e:q["failure_type"]=type(e).__name__
        rows.append(q)
    need(len(rows)==expected_count)
    m=material_scope(source,key,export_ptr,w,b,project)
    ready=sum(all(r.get(k) is True for k in ("single_material_slot","source_renderer_enabled","export_renderer_enabled","ordered_material_edges_exact","mesh_geometry_exact","hierarchy_exact","reduced_scene_closed")) for r in rows)
    return dict(renderer=base,renderer_rows=rows,original_renderer_filter_mesh_graphs_exact=sum(r.get("export_renderer_filter_mesh_edges_exact") is True for r in rows),ordered_material_graphs_exact=sum(r["ordered_material_edges_exact"] for r in rows),mesh_geometry_exact=sum(r["mesh_geometry_exact"] for r in rows),hierarchy_exact=sum(r["hierarchy_exact"] for r in rows),reduced_scene_closure_exact=sum(r["reduced_scene_closed"] for r in rows),single_material_scene_ready=ready,fifth_material=m,mesh_missing_provider_count=len(providers),mesh_missing_pinned_provider_bytes=sum(source.records.get("Raft_Data/"+n,(None,0))[1] for n in providers),scene_packet_ready=ready>0 and m["material_saved_values_and_texture_edges_exact"] and m["texture_top_exact"]==m["distinct_nonnull_textures"])

def observe(source,chosen,*,hierarchy_hook=None,packet_hook=None):
    w,b=(load(tx.ROOT/n) for n in ("w1.json","b02.json"))
    old=bridge.renderer_census;old_stream=source.stream;result={}
    def wrap(src,t,key,p,project):
        def inspect(project,matches,rt,export_ptr):
            q=renderer_scope(src,t,key,project,matches,rt,export_ptr,w,b,hierarchy_hook=hierarchy_hook,packet_hook=packet_hook);result.update(q);return q["renderer"]
        return old(src,t,key,p,project,inspection_hook=inspect)
    bridge.renderer_census=wrap;source.stream=lambda name:staged_stream(source,name)
    try:q=bridge.observe(source,chosen)
    finally:bridge.renderer_census=old;source.stream=old_stream
    need(q["matching_mesh_renderer_export_exact"]==3 and q["exact_inventory_unchanged"] and len(result["renderer_rows"])==3)
    result.update(inventory_unchanged=True,additional_stream_providers_acquired=False,preserved_consumer_admitted_for_repair=False,unity_scene_import=False)
    return result

def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","tool","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    result=dict(status="INCONCLUSIVE",phase="history_and_source",run_id=a.run_id,production_modified=False,game_runtime=False,full_game_fanout_verified=False,physical_phone=False,original_payload_exported=False,XAPK=False)
    old=tx.identity_plan;captured={}
    def hook(cfg,src,chosen):
        base=old(cfg,src,chosen);result["phase"]="fifth_bounded_scene_graph_and_resource_scope"
        try:captured.update(observe(src,chosen))
        except Exception as e:result["scene_scope_failure_type"]=type(e).__name__;raise
        return base
    try:
        history();tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured.get("inventory_unchanged") is True)
        result.update(captured,status="OBSERVED_PRESERVED_CONSUMER_BOUNDED_SCENE_SCOPE",phase="complete",source_rehash_gate_passed=True)
    except Exception as e:result.update(failure_type=type(e).__name__,failure_reason="private_failure")
    finally:tx.identity_plan=old
    a.out.write_text(json.dumps(result,sort_keys=True)+"\n");print("WM01_FIFTH_SCENE_SCOPE "+json.dumps(result,sort_keys=True))
    return 0 if result["status"].startswith("OBSERVED_") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_ordered_materials(self):
        g="a"*32;h="b"*32;owner="c"*32;k=("x",1);j=("x",2)
        p=lambda g:dict(fileID="2100000",guid=g,type="2")
        targets={k:(2100000,g,"2"),j:(2100000,h,"2")}
        self.assertTrue(ordered_edges([k,j],[p(g),p(h)],owner,targets))
        self.assertFalse(ordered_edges([k,j],[p(h),p(g)],owner,targets))
        self.assertFalse(ordered_edges([k,j],[p(g)],owner,targets))
    def test_missing_provider_never_acquired(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as d:
            s=SimpleNamespace(a=SimpleNamespace(original=Path(d)),records={"Raft_Data/test.resS":("single",1,"0"*64)})
            with self.assertRaisesRegex(ValueError,"provider_not_already_staged"):staged_stream(s,"test.resS")
if __name__=="__main__":raise SystemExit(main())
