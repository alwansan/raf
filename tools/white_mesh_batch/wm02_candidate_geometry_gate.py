"""WM02 private baseline geometry gate for the 180 metadata candidates.
Read-only. No stream acquisition, shader install, draw, production or game proof.
All source and exported identities and geometry bytes stay private.
"""
import re,unittest
from collections import Counter,defaultdict
from pathlib import Path
import yaml
from tools.white_mesh_batch import wm02_renderer_slot_mesh_census as base
from scripts import gt_verify_original_mesh_export as geo

tx=base.tx;need=base.need;fanout=base.fanout
STATUS="OBSERVED_WM02_CANDIDATE_GEOMETRY_AND_FILTER_GATE"
MAX_BYTES=512*1024**2
MAX_MESH=64*1024**2

def history():
    base.history()
    p=base.load(Path("clients/WHITE_MESH/actual-48308445930.json"))
    q=p["observation"];s=q["wm02_export_projection"];m=q["wm02_metadata_candidate_population"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["successful_steps"],p["authored_controls"])==
         (48308445930,148318907484,"36c61a2ba44bd7c77f50f22c3e1288a910084f06","success",16,4))
    need(p["cleanup_success"] and q["status"]==base.STATUS and q["source_rehash_gate_passed"] and q["inventory_unchanged"])
    need((q["source_matching_renderers"],q["source_matching_slots"],q["source_reciprocal_mesh_links"],q["source_mesh_link_unproved"],q["source_distinct_mesh_identities"])==(13874,16718,13837,37,102))
    need(s["projection_exact_objects"]==13874 and s["exact_slots"]==16718 and not s["mismatched_slots"])
    need(tuple(m[k] for k in ("metadata_candidate_renderers","metadata_candidate_distinct_material_mesh_pairs","metadata_candidate_distinct_materials","metadata_candidate_distinct_meshes"))==(180,14,8,14))
    need(not m["candidate_geometry_bytes_exact"] and not m["candidate_runtime_ready"] and not q["white_mesh_repair_verified"])
    return q

def candidates(hits,links,descriptors,admitted):
    ready={}
    for rk in sorted(admitted&links.keys()):
        mk,fid,count,enabled=links[rk];d=descriptors[mk]
        if count!=1 or not enabled or not d.get("single_triangle_submesh") or d["storage"] not in ("inline_descriptor","stream_verified"):continue
        need(len(hits[rk])==1 and hits[rk][0][0]==0)
        # Historical population used no verified streams. Refuse scope expansion.
        need(d["storage"]=="inline_descriptor")
        ready[rk]=(mk,(33,rk[1],fid),hits[rk][0][1])
    need(len(ready)==180 and len({v[0] for v in ready.values()})==14 and len({v[2] for v in ready.values()})==8)
    need(len({(v[0],v[2]) for v in ready.values()})==14)
    return ready

def unique_traces(t,keys):
    found,_=tx.prior.trace_targets(t,keys);rev=defaultdict(set)
    for r in t["objects"]:
        try:
            k=(r["class_id"],*tx.prior.graph.identity(r["source"]))
            v=tx.prior.census.export_key(tx.prior.graph.pointer(r["export"]))
            rev[v].add(k)
        except Exception:continue
    return {k:v for k,v in found.items() if rev[v]=={k}}

def scene_documents(raw):
    need(raw.lstrip(b"\xef\xbb\xbf").startswith(b"%YAML"))
    text=raw.decode("utf-8-sig").replace("\r\n","\n")
    heads=list(re.finditer(r"(?m)^---[^\n]*$",text));need(0<len(heads)<=fanout.MAX_DOCS)
    index={}
    for i,h in enumerate(heads):
        m=fanout.HEAD.fullmatch(h.group());need(m is not None)
        fid=fanout.integer(m[2]);need(fid!=0 and fid not in index)
        index[fid]=(int(m[1]),m[3],h.end(),heads[i+1].start() if i+1<len(heads) else len(text))
    def read(fid,cls,root):
        kind,stripped,lo,hi=index[fid];need(kind==cls and not stripped and hi-lo<=16*1024**2)
        row=yaml.load(text[lo:hi],Loader=fanout.UniqueLoader)
        need(type(row) is dict and set(row)=={root} and type(row[root]) is dict)
        return row[root]
    return read

def local_target(p,owner):
    k,v=fanout.pointer(p,owner);need(k=="local" and v is not None)
    return v

def filter_edge(read,renderer,filter_,mesh,material,exact):
    # Exact trace-derived identities and a shared reciprocal exported GameObject.
    owner,rfid=renderer;fg,ffid=filter_;need(owner==fg)
    r=read(rfid,23,"MeshRenderer");f=read(ffid,33,"MeshFilter")
    go=local_target(r["m_GameObject"],owner);need(go==local_target(f["m_GameObject"],owner))
    g=read(go[1],1,"GameObject");rows=g["m_Component"];need(type(rows) is list and len(rows)<=4096)
    comps=[]
    for row in rows:
        need(type(row) is dict and set(row)=={"component"})
        comps.append(local_target(row["component"],owner))
    need(len(comps)==len(set(comps)) and renderer in comps and filter_ in comps)
    need(r["m_Enabled"]=="1" and type(r["m_Materials"]) is list and len(r["m_Materials"])==1)
    need(base.projection.project_slots(r["m_Materials"],[(0,material)],exact,owner)["projection_exact"])
    k,v=fanout.pointer(f["m_Mesh"],owner)
    need(v==mesh and (k=="native" or (k=="local" and mesh[0]==owner)))
    return True

def bounded_read(path,remaining):
    size=path.stat().st_size;limit=tx.join.LIMIT if path.suffix.lower()==".unity" else fanout.MAX_FILE
    need(0<size<=min(remaining,limit))
    if size>fanout.MAX_FILE:
        reader,pinned=tx.join.safe_scene_reader(path);need(pinned==size)
        raw=reader(path,min(fanout.MAX_FILE,remaining))
    else:raw=fanout.snapshot(path,min(fanout.MAX_FILE,remaining))
    need(len(raw)==size);return raw

def projection_equivalent(actual,expected,*,augmented=False):
    # Augmented export can legitimately have different file grouping and size.
    # Every object/slot admission and all failure counters must still match.
    if not augmented:return actual==expected
    layout={"files_read","selected_files","target_files","yaml_bytes_read"}
    return {k:v for k,v in actual.items() if k not in layout}=={k:v for k,v in expected.items() if k not in layout}

def observe(source,project,w,t,hits,links,descriptors,admitted,exact,o,*,augmented=False):
    prior=history();need(o["source_matching_renderers"]==prior["source_matching_renderers"] and projection_equivalent(o["wm02_export_projection"],prior["wm02_export_projection"],augmented=augmented))
    ready=candidates(hits,links,descriptors,admitted)
    meshes={(43,*v[0]) for v in ready.values()};keys=set(ready)|meshes|{v[1] for v in ready.values()}
    traced=unique_traces(t,keys)
    ix=tx.resources.file_index(project,{g for g,fid in traced.values()})
    total=0;mesh_state={};drifts=Counter();zero_count=0
    folder=source.a.original/"Raft_Data"
    o["phase"]="wm02_candidate_geometry_bytes"
    for k in sorted(meshes):
        v=traced.get(k)
        if v is None:mesh_state[k]="trace_unproved";continue
        try:
            path=ix[v[0]][0];size=path.stat().st_size
            need(path.suffix.lower()==".asset" and path.is_file() and not path.is_symlink() and 0<size<=min(MAX_MESH,MAX_BYTES-total))
            total+=size
            tree=source.obj(k[1:],"Mesh").read_typetree(check_read=False)
            need(geo.source_stream_descriptor(tree["m_StreamData"])[2]==0)
            expected=geo.source_geometry(tree,folder,source.records,set())
            need(expected["vertex_count"]>0 and expected["vertex_buffer"][0]>0 and expected["index_buffer"][0]>0)
            actual=geo.export_geometry(path,v[1])
            diffs,zeros=geo.compare_geometry(expected,actual)
            if diffs:mesh_state[k]="geometry_drift";drifts.update(diffs)
            elif zeros:mesh_state[k]="bind_pose_zero_sign_only";zero_count+=zeros
            else:mesh_state[k]="strict_exact"
        except Exception:mesh_state[k]="mesh_decode_or_asset_unproved"
    need(len(mesh_state)==14)
    o["phase"]="wm02_candidate_exact_export_filter_edges"
    groups=defaultdict(list);edge_state={}
    for rk,(mk,fk,mat) in ready.items():
        kk=(43,*mk)
        if not all(k in traced for k in (rk,fk,kk)):
            edge_state[rk]="trace_unproved";continue
        r,f,m=(traced[k] for k in (rk,fk,kk))
        if r[0]!=f[0]:edge_state[rk]="owner_mismatch";continue
        groups[r[0]].append((rk,r,f,m,mat))
    for g,rows in sorted(groups.items()):
        try:
            path=ix[g][0];need(path.suffix.lower() in (".unity",".prefab",".asset"))
            raw=bounded_read(path,MAX_BYTES-total);total+=len(raw)
            read=scene_documents(raw);del raw
        except Exception:
            for rk,*_ in rows:edge_state[rk]="scene_document_unproved"
            continue
        for rk,r,f,m,mat in rows:
            try:need(filter_edge(read,r,f,m,mat,exact));edge_state[rk]="exact"
            except Exception:edge_state[rk]="edge_or_component_unproved"
        del read
    need(len(edge_state)==180 and total<=MAX_BYTES)
    strict={rk for rk,v in ready.items() if edge_state[rk]=="exact" and mesh_state[(43,*v[0])]=="strict_exact"}
    relaxed={rk for rk,v in ready.items() if edge_state[rk]=="exact" and mesh_state[(43,*v[0])]=="bind_pose_zero_sign_only"}
    strict_pairs={(ready[k][0],ready[k][2]) for k in strict}
    o["wm02_candidate_geometry_gate"]=dict(
        candidate_renderers=180,candidate_distinct_meshes=14,candidate_distinct_materials=8,
        mesh_results=dict(Counter(mesh_state.values())),geometry_drift_fields=dict(drifts),
        bind_pose_zero_sign_differences=zero_count,filter_edge_results=dict(Counter(edge_state.values())),
        strict_joint_renderers=len(strict),zero_sign_only_joint_renderers=len(relaxed),
        strict_joint_distinct_pairs=len(strict_pairs),strict_joint_distinct_meshes=len({k[0] for k in strict_pairs}),
        strict_joint_distinct_materials=len({k[1] for k in strict_pairs}),
        measured_export_bytes=total,trace_keys_requested=len(keys),trace_keys_unique=len(traced),
        actual_hierarchy_transform_exact=False,material_texture_closure_same_export=False,
        shader_installed=False,renderer_draw_verified=False,runtime_ready=False)
    o["wm02_candidate_geometry_measurement_complete"]=True

class Controls(unittest.TestCase):
    def test_receipt(self):history()
    def test_scene_identity(self):
        raw=b"%YAML 1.1\n--- !u!33 &4\nMeshFilter:\n  m_Mesh: {fileID: 6}\n"
        self.assertEqual(scene_documents(raw)(4,33,"MeshFilter")["m_Mesh"]["fileID"],"6")
        with self.assertRaises(ValueError):scene_documents(raw+raw.split(b"\n",1)[1])
        with self.assertRaises(ValueError):scene_documents(raw)(4,23,"MeshRenderer")
    def test_edges_require_reciprocity_and_pointer_kind(self):
        g="1"*32;m="2"*32;mat="3"*32
        local=lambda n:{"fileID":str(n)}
        native=lambda n,h,t="2":{"fileID":str(n),"guid":h,"type":t}
        rows={2:{"m_GameObject":local(1),"m_Enabled":"1","m_Materials":[native(2100000,mat)]},
              3:{"m_GameObject":local(1),"m_Mesh":native(4300000,m)},
              1:{"m_Component":[{"component":local(2)},{"component":local(3)}]}}
        read=lambda fid,cls,root:rows[fid]
        args=(read,(g,2),(g,3),(m,4300000),"m",{"m":(2100000,mat,"2")})
        self.assertTrue(filter_edge(*args))
        rows[3]["m_Mesh"]=native(4300000,m,"3")
        with self.assertRaises(ValueError):filter_edge(*args)
        rows[3]["m_Mesh"]=native(4300000,m);rows[1]["m_Component"].pop()
        with self.assertRaises(ValueError):filter_edge(*args)
    def test_signed_zero_not_strict(self):
        a={"bind_pose_matrices":((geo.float32(0.),),)}
        b={"bind_pose_matrices":((geo.float32(-0.),),)}
        self.assertNotEqual(a,b);self.assertEqual(geo.compare_geometry(a,b),([],1))

if __name__=="__main__":
    history()
    raise SystemExit(base.main(candidate_hook=observe,status=STATUS,marker="WM02_CANDIDATE_GEOMETRY_GATE"))
