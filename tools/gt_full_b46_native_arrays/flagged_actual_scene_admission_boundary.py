"""Count the whole actual traced scene container reference boundary.
No original content, GUID, fileID, path or arbitrary exception text is published.
A static anchor or planned asset target is not an actual Unity import proof.
"""
import argparse,contextlib,json,unittest
from collections import Counter
from pathlib import Path
from tools.gt_full_b46_native_arrays import flagged_same_export_graph_gate as gate
from tools.gt_full_b46_native_arrays import flagged_scene_admission_boundary as boundary
from tools.gt_top_resource_closure import probe
from tools.gt_shader_fanout import audit as native
from scripts.gt_particle108_local_texture_document import strict_mapping
from scripts import gt_zip2_payloads as zip2

def need(ok,code):gate.need(ok,code)

def plan_keys(plan):
    normalized=gate.source_scope(plan["rows"])
    render={k for row in normalized for k in row[:2]}
    meshes={row[2] for row in normalized}
    material_shader={k for row in normalized for k in row[3:]}
    textures={tuple(x) for x in plan["texture_targets"]}
    need(len(render)==1260 and len(meshes)==130 and len(material_shader)==17 and len(textures)==49,"boundary_scope")
    return render,meshes,material_shader,textures

def exact_index(trace,classes,keys):
    targets,bad,_=gate.trace_index(trace,classes,keys)
    need(not bad and set(targets)==keys and len(set(targets.values()))==len(keys),"boundary_trace")
    return targets

def known_registry(project):
    paths,_=native.registry.physical_entries(project/"Assets")
    registry={};duplicates=set()
    for p in paths:
        if p.suffix!=".meta":continue
        text=native.snapshot(p,4*1024*1024).decode("utf-8-sig").replace("\r\n","\n")
        g,folder=native.registry.meta_identity(text)
        if folder:continue
        target=p.with_suffix("")
        need(target in paths,"boundary_registry")
        if g in registry:duplicates.add(g)
        else:registry[g]=target
    return registry,duplicates

def run(a,out):
    p=a.private.resolve();root=p/"export-input";project=p/"export-project"/"ExportedProject"
    prior=json.loads(a.receipt.read_text())
    need(prior["phase"]=="complete" and prior["source_unchanged"] is True and prior["all_native_graphs_exact"] is True and prior["all_actual_export_mesh_geometry_exact"] is True and prior["private_scene_post_repair_context"]["all_selected_relative_scene_chains_exact"] is True,"boundary_prior")
    plan=json.loads((p/"actual-export-plan.json").read_text());rkeys,mkeys,mskeys,tkeys=plan_keys(plan)
    w1=json.loads((p/"w1-private.json").read_text());rt=json.loads((p/"renderer-private.json").read_text());tt=json.loads((p/"texture-private.json").read_text())
    need(w1["export_instance"]==rt["export_instance"]==tt["export_instance"],"boundary_instance")
    render=exact_index(rt,{23,33},rkeys)
    mesh=exact_index(rt,{43},mkeys)
    ms=exact_index(w1,{21,48},mskeys)
    # Source texture classes are independently verified via actual source objects.
    import UnityPy
    groups={}
    for owner,pid in tkeys:groups.setdefault(owner,set()).add(pid)
    typed=set()
    for owner,ids in sorted(groups.items()):
        env=UnityPy.load(str(root/"Raft_Data"/owner))
        for pid in ids:
            o=env.file.objects.get(pid)
            need(o is not None and o.type.name in ("Texture2D","Texture2DArray"),"boundary_texture_type")
            typed.add((28 if o.type.name=="Texture2D" else 187,owner,pid))
        del env
    need(len(typed)==49 and sum(k[0]==28 for k in typed)==48,"boundary_texture_type")
    textures=exact_index(tt,{28,187},typed)
    admitted=set(mesh.values())|set(ms.values())|set(textures.values())
    need(len(admitted)==196 and len({g for g,fid in admitted})==196,"boundary_identity")
    guids={g for g,fid in render.values()}
    registry,duplicates=known_registry(project)
    need(not duplicates&({g for g,fid in admitted}|guids) and ({g for g,fid in admitted}|guids)<=set(registry),"boundary_registry")
    need(not guids&{g for g,fid in admitted},"boundary_identity")
    documents={};kinds=Counter();total=0
    for g in sorted(guids):
        path=registry[g];kind=path.suffix.lower()
        need(kind in (".unity",".prefab",".asset"),"boundary_container_kind")
        data=native.snapshot(path,native.MAX_FILE);total+=len(data)
        need(total<=512*1024*1024,"boundary_budget")
        documents[g]=data;kinds[kind]+=1
    # Each exact renderer/filter source anchor must occur in the actual native
    # document of its matching class, not a stripped placeholder.
    headers={g:boundary.split_documents(raw)[0] for g,raw in documents.items()}
    need(all(headers[g].get(fid)==(key[0],False) for key,(g,fid) in render.items()),"boundary_selected_anchor")
    out.update(phase="census",selected_renderer_filter_anchors=1260,selected_mesh_material_shader_texture_identities=196,container_kind_counts=dict(kinds),container_bytes=total,duplicate_registry_guids=len(duplicates))
    # A duplicate unadmitted GUID cannot be treated as a uniquely known target.
    result=boundary.census(documents,admitted,set(registry)-duplicates,strict_mapping)
    # Rehash the pinned original payload scope after the census.
    known=zip2.manifest(a.zip2);rels=set(plan["owners"])|set(plan["providers"])
    need(all(zip2.fingerprint(root/r)==(known[r][1],known[r][2]) for r in rels),"boundary_source_drift")
    out.update(result,status="OBSERVED_FLAGGED_ACTUAL_SCENE_ADMISSION_BOUNDARY",phase="complete",source_unchanged=True,original_full_scene_dependency_closure_verified=False,original_scene_import_verified=False,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def test_index_rejects_alias(self):
        g="a"*32
        rows=[dict(class_id=43,source=dict(owner="a",path_id=i),export=dict(file_id=43,guid=g,type=2)) for i in (1,2)]
        with self.assertRaises(ValueError):exact_index(dict(schema_version=1,objects=rows),{43},{(43,"a",1),(43,"a",2)})
    def test_index_requires_all(self):
        with self.assertRaises(ValueError):exact_index(dict(schema_version=1,objects=[]),{43},{(43,"a",1)})

def main():
    p=argparse.ArgumentParser()
    for k in ("private","receipt","zip2","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    out=dict(status="INCONCLUSIVE_FLAGGED_ACTUAL_SCENE_ADMISSION_BOUNDARY",phase="start",production=False,device=False,XAPK=False,original_payload_exported=False,original_identifiers_exported=False)
    try:
        with (a.private/"scene-boundary-private.log").open("x") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):run(a,out)
    except Exception as ex:
        out["rejection"]="private_contract_unproven"
        if type(ex) is ValueError and len(ex.args)==1 and ex.args[0] in ("boundary_scope","boundary_trace","boundary_registry","boundary_prior","boundary_instance","boundary_texture_type","boundary_identity","boundary_container_kind","boundary_budget","boundary_selected_anchor","boundary_source_drift"):out["rejection"]=ex.args[0]
    a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("GT_FLAGGED_ACTUAL_SCENE_BOUNDARY "+json.dumps(out,sort_keys=True))
    return 0 if out["phase"]=="complete" else 2

if __name__=="__main__":raise SystemExit(main())
