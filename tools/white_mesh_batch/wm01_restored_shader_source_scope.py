"""All authenticated source consumers of the two repaired shader identities.

Identity census is separate from saved-texture schema admission and export
sampling. No private keys/paths/texture data are published. No Unity/exporter
run is needed for this source-only diagnostic.
"""
import argparse,contextlib,gc,json,tempfile,unittest
from collections import Counter
from pathlib import Path
from tools.white_mesh_batch import wm01_restored_shader_scope as prior
from tools.white_mesh_batch import wm01_scene_shader_transaction as tx
from tools.white_mesh_batch import all_owner_census as owners
from tools.gt_active_dummy_graphs import audit as active
from tools.gt_original_light_hierarchy.audit import Graph,kind,local
from scripts.w1_probe_original_shader_links import resolve_pointer
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
need=tx.need;load=tx.load

def history():
    prior.history()
    a=load(Path("clients/WHITE_MESH/actual-47538568740.json"));q=a["observation"]
    need(a["run_id"]==47538568740 and a["job_id"]==145731432515 and a["head_sha"]=="bafd382e5b1e36eb38031e3d635ec093831139ee" and a["conclusion"]=="failure")
    need(q["status"]=="INCONCLUSIVE" and q["phase"]=="private_scene_shader_pointer_transaction" and q["texture_export_closure_verified"] is True and q["mesh_geometry_exact"] is True and "source_materials_by_shader" not in q)

def material_partition(mats,expected):
    first={k for k,m in mats.items() if m["shader"]==0}
    return dict(slot0_identity_set_exact=first==set(expected),slot0_identity_count=len(first),
                material_identity_counts=[sum(m["shader"]==i for m in mats.values()) for i in range(2)],
                typed_saved_texture_schema_counts=[sum(m["shader"]==i and m["schema"] for m in mats.values()) for i in range(2)],
                above_previous_export_material_cap=len(mats)>512)

def observe(a,root,paths,records,rows,materials,shader,out):
    import UnityPy
    need(len(paths)==82)
    out["phase"]="exact_source_shader_keys"
    other=tx.shader_identity(paths,rows,materials,shader)
    keys=(shader,(other["owner"],other["path_id"]));need(keys[0]!=keys[1])
    out["same_exact_two_shader_keys"]=True
    mats={};issues=Counter();totals=Counter();per=[Counter(),Counter()]
    out["phase"]="source_material_identity_census"
    for n,p in sorted(paths.items()):
        f=UnityPy.load(str(p)).file;ext=[x.path for x in f.externals]
        for pid,obj in f.objects.items():
            if obj.type.name!="Material":continue
            totals["all_materials"]+=1
            try:
                t=obj.read_typetree(check_read=False);key=resolve_pointer(n,ext,t["m_Shader"])
            except Exception:issues["shader_pointer_or_material_schema_unproved"]+=1;continue
            if key not in keys:continue
            i=keys.index(key);k=(n,pid);need(k not in mats)
            # Preserve identity even if this material's texture schema is not
            # admitted. Never misclassify a missing texture as a null slot.
            m=dict(shader=i,schema=False);mats[k]=m;per[i]["identity_matches"]+=1
            try:
                slots=normalize_texenvs(t["m_SavedProperties"]["m_TexEnvs"])
                targets=set();null=0
                for (fid,pid2),uv in slots.values():
                    if pid2:
                        x=resolve_pointer(n,ext,dict(m_FileID=fid,m_PathID=pid2));need(x is not None)
                        targets.add(x)
                    else:need(fid==0);null+=1
                m["schema"]=True;m["targets"]=targets
                per[i]["schema_admitted"]+=1;per[i]["saved_slots"]+=len(slots)
                per[i]["null_slots"]+=null;per[i]["nonnull_slots"]+=len(slots)-null
            except Exception:per[i]["matched_material_texture_schema_unproved"]+=1
        del f;gc.collect()
    out.update(material_partition(mats,materials),source_material_objects_scanned=totals["all_materials"],
               source_material_scan_unproved=dict(issues),source_material_rows_by_shader=[dict(c) for c in per])
    need(out["slot0_identity_set_exact"] and all(n>0 for n in out["material_identity_counts"]))
    out["phase"]="source_renderer_activity_and_mesh_graph"
    c=[Counter(),Counter()];resource=[Counter(),Counter()];scenes=[set(),set()];used=[set(),set()]
    meshes=[set(),set()];pairs=[set(),set()];typed_pairs=[set(),set()]
    scene_overlap=Counter();selected=Counter();renderer_issues=Counter()
    for n,p in sorted(paths.items()):
        f=UnityPy.load(str(p)).file;ext=[x.path for x in f.externals];g=None
        is_scene=n in owners.SCENES
        def resolve(v):return resolve_pointer(n,ext,v)
        for rid,obj in f.objects.items():
            cls=obj.type.name
            if cls not in owners.RENDERERS:continue
            renderer_issues["renderers_scanned"]+=1
            try:
                d=obj.read_typetree(check_read=False);ps=d["m_Materials"];need(type(ps) is list)
            except Exception:renderer_issues["material_list_unproved"]+=1;continue
            refs=[];unproved=False
            for ptr in ps:
                try:refs.append(resolve(ptr))
                except Exception:refs.append(None);unproved=True;renderer_issues["material_pointer_unproved"]+=1
            hit=[(j,k,mats[k]["shader"]) for j,k in enumerate(refs) if k in mats]
            if not hit:continue
            ids=set(i for _,_,i in hit)
            try:
                if g is None:g=Graph(list(f.objects.values()))
                state,go=active.context(g,rid);need(state in owners.STATES)
            except Exception:state,go="unknown",None
            for i in ids:
                q=(c if is_scene else resource)[i];h=[(j,k) for j,k,z in hit if z==i]
                q["matching_renderers"]+=1;q["matching_slots"]+=len(h)
                q["state_"+state]+=1;q["class_"+cls]+=1
                if state=="active":
                    q["active_slots"]+=len(h)
                    if is_scene:
                        scenes[i].add(n);used[i].update(k for _,k in h)
                        q["active_single_slot" if len(refs)==1 else "active_multi_slot"]+=1
            if not is_scene or state!="active":continue
            if len(ids)==2:scene_overlap["active_renderers_using_both_shaders"]+=1
            if cls!="MeshRenderer":continue
            for i in ids:c[i]["active_mesh_renderer_candidates"]+=1
            try:
                fs=[x for x in g.ids(go) if kind(g.table[x])==("MeshFilter",33)]
                need(len(fs)==1 and local(g.body(fs[0])["m_GameObject"],g.table,{("GameObject",1)})==go)
                mesh=resolve(g.body(fs[0])["m_Mesh"]);need(mesh is not None and mesh[0] in paths)
                need(not unproved and all(k is None or k[0] in paths for k in refs))
            except Exception:
                for i in ids:c[i]["active_mesh_graph_unproved"]+=1
                continue
            in_scope=all(k is not None and k in mats for k in refs)
            schemas=in_scope and all(mats[k]["schema"] for k in refs)
            for j,k,i in hit:
                c[i]["admitted_active_mesh_slots"]+=1
                meshes[i].add(mesh);pairs[i].add((k,mesh))
                if in_scope:c[i]["all_ordered_slots_in_two_shader_scope"]+=1
                if schemas:
                    c[i]["all_ordered_slots_schema_admitted"]+=1;typed_pairs[i].add((k,mesh))
        del g,f;gc.collect()
    for i in range(2):
        c[i].update(distinct_active_scene_owners=len(scenes[i]),distinct_active_materials=len(used[i]),distinct_admitted_mesh_links=len(meshes[i]),distinct_admitted_material_mesh_pairs=len(pairs[i]),distinct_all_slots_schema_admitted_pairs=len(typed_pairs[i]))
    out.update(source_scene_counts_by_shader=[dict(q) for q in c],source_resource_counts_by_shader=[dict(q) for q in resource],source_renderer_scan_counts=dict(renderer_issues),source_overlap_counts=dict(scene_overlap),source_scope_scene_owners_scanned=40,source_scope_resource_owners_scanned=42)
    # Recheck the established 1772 cohort (MeshRenderer active only).
    need(c[0]["active_mesh_renderer_candidates"]==1772 and c[0]["admitted_active_mesh_slots"]==1772 and c[0]["distinct_admitted_mesh_links"]==15)
    out["scope_source_population_exact"]=True

def main():
    p=argparse.ArgumentParser()
    for n in ("manifest","out"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",original_payload_exported=False,game_runtime=False,white_mesh_repair_verified=False,production_modified=False,XAPK=False,actual_export_scope_verified=False)
    try:
        history();cfg=tx.config(a.manifest,a.out,a.run_id)
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
            private={}
            tx.domain.direct.run(cfg,private,multi_geometry_hook=lambda *args:observe(*args[:-1],o))
            need(private["source_owners_rehashed"] is True and o["scope_source_population_exact"] is True)
        o.update(status="OBSERVED_EXACT_TWO_SHADER_SOURCE_CONSUMER_CENSUS",phase="complete",source_owners_rehashed=True)
    except Exception as e:
        o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_RESTORED_SHADER_SOURCE_SCOPE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith("OBSERVED_") else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_identity_separate_from_schema(self):
        a=("a",1);b=("a",2);c=("b",1)
        q=material_partition({a:{"shader":0,"schema":True},b:{"shader":0,"schema":False},c:{"shader":1,"schema":False}},{a,b})
        self.assertTrue(q["slot0_identity_set_exact"]);self.assertEqual(q["material_identity_counts"],[2,1]);self.assertEqual(q["typed_saved_texture_schema_counts"],[1,0])
    def test_previous_cap_not_identity_gate(self):
        q=material_partition({("a",i):dict(shader=1,schema=True) for i in range(513)},set())
        self.assertTrue(q["above_previous_export_material_cap"]);self.assertEqual(q["material_identity_counts"],[0,513])
if __name__=="__main__":raise SystemExit(main())
