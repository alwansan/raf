"""Stage a source-traced exported renderer subset, not an original full scene.
Exact original exported assets+metas, 5 actual ancestry nodes, and exact
renderer/filter documents. Prune only other component and child-list entries.
Actual Unity import A/B/A runs separately in a guarded private project.
"""
import argparse,contextlib,json,re,shutil,tempfile,unittest
from pathlib import Path
from collections import Counter
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_scene_shader_transaction as tx
from tools.white_mesh_batch import wm01_scene_export_join as join
from tools.white_mesh_batch import wm01_scene_export_hierarchy as hierarchy
from tools.white_mesh_batch import active_scene_five_materials as cohort
from tools.white_mesh_batch import wm01_direct_multi_closure as closure
from tools.gt_rank2_b46_provenance import audit as traces
from tools.gt_top_original_renderer import probe as graph
from tools.gt_top_resource_closure import probe as resources
from tools.gt_distinct_rank_candidate import audit as candidate
from tools.gt_distinct_rank_scene_draw import audit as draw
from scripts.b05_verify_material_texenv_bindings import normalize_texenvs
from scripts.gt_particle108_local_texture_document import strict_mapping
from scripts.verify_exported_material_texture_links import RESERVED_META_GUIDS,meta_identity

ROOT=Path("wm01-scene-import-private")
need=tx.need;load=tx.load;sha=tx.sha
def history():
    tx.history()
    a=load(Path("clients/WHITE_MESH/actual-47522691604.json"));q=a["observation"];v=a["shader_verify"]
    need(a["run_id"]==47522691604 and a["job_id"]==145682310144 and a["head_sha"]=="99e7c93f108d7af896a884302a68f9b4e3e8142e" and a["conclusion"]=="success")
    need(q["status"]=="OBSERVED_PRIVATE_SCENE_SHADER_POINTER_ABA" and q["candidate_source_identity_exact"] is True and q["complete_asset_rollback_exact"] is True and q["persistent_material_pointer_changes"]==2 and q["protected_existing_asset_files"]==30456 and q["texture_export_closure_verified"] is True and q["source_owners_rehashed"] is True)
    need(v["decoded_pairs"]==v["source_named_graph_exact_pairs"]==524 and v["source_exact_io_pairs"]==484 and q["unity_scene_import_verified"] is False)

def replace_list(body,name,rows):
    # Only an exact top-level YAML sequence field. Do not modify other scalars.
    pattern=r"(?m)^  "+name+r":[^\n]*(?:\n  -[^\n]*)*"
    matches=list(re.finditer(pattern,body));need(len(matches)==1)
    m=matches[0]
    text="  "+name+":"+(("\n"+"\n".join("  - "+s for s in rows)) if rows else " []")
    return body[:m.start()]+text+body[m.end():]

def reduce_scene(raw,go,rid,fid,*,expected_depth=5,documents=None):
    need(type(expected_depth) is int and 1<=expected_depth<=256)
    d=hierarchy.SceneDocs(raw) if documents is None else documents
    observed=d.ancestry(go,rid,fid);need(len(observed["chain"])==expected_depth and all(a for a,_ in observed["chain"]))
    t=d.transform(go);child=None;selected={rid,fid};updates={};pruned_components=0;pruned_children=0
    while t:
        b=d.body(t,{4,224});owner=hierarchy.local_id(b["m_GameObject"])
        body,ids=d.components(owner)
        kept=[i for i in ids if i==t or (owner==go and i in (rid,fid))]
        need(set(kept)==({t,rid,fid} if owner==go else {t}))
        c=[hierarchy.local_id(k) for k in b["m_Children"]];kids=[] if child is None else [child];need(all(k in c for k in kids))
        selected.update((owner,t));updates[owner]=("m_Component",["component: {fileID: "+str(i)+"}" for i in kept]);updates[t]=("m_Children",["{fileID: "+str(i)+"}" for i in kids])
        pruned_components+=len(ids)-len(kept);pruned_children+=len(c)-len(kids)
        child=t;t=hierarchy.local_id(b["m_Father"],True)
    need(len(selected)==2*expected_depth+2)
    pieces=["%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"];external=set()
    for i in sorted(selected,key=lambda i:d.rows[i][2]):
        c,stripped,a,b=d.rows[i];need(not stripped)
        body=d.text[a:b]
        if i in updates:body=replace_list(body,*updates[i])
        v=strict_mapping(body);need(len(v)==1)
        stack=[v]
        while stack:
            x=stack.pop()
            if isinstance(x,dict):
                if "fileID" in x:
                    need(set(x) in ({"fileID"},{"fileID","guid","type"}))
                    n=x["fileID"];g=x.get("guid","0"*32);k=x.get("type",0)
                    need(type(n) is int and type(k) is int and isinstance(g,str) and re.fullmatch("[0-9a-fA-F]{32}",g))
                    if g=="0"*32:need(k==0 and (n==0 or n in selected))
                    else:need(n!=0);external.add((g.lower(),n,k))
                else:stack.extend(x.values())
            elif isinstance(x,list):stack.extend(x)
        pieces.append(f"--- !u!{c} &{i}"+body)
        if not body.endswith("\n"):pieces.append("\n")
    result="".join(pieces).encode();need(len(result)<=4*1024**2)
    check=hierarchy.SceneDocs(result)
    need(check.ancestry(go,rid,fid)==observed and set(check.rows)==selected)
    for i in (rid,fid):
        x,y=check.rows[i],d.rows[i]
        need(check.text[x[2]:x[3]]==d.text[y[2]:y[3]])
    return result,observed,external,dict(scene_documents=2*expected_depth+2,pruned_components=pruned_components,pruned_child_edges=pruned_children,renderer_filter_yaml_exact=True)

def copy_asset(project,payload,path,guid,files):
    rel=path.relative_to(project).as_posix()
    need(rel.startswith("Assets/") and path.is_file() and not any(p.is_symlink() for p in (path,*path.parents)))
    dest=payload/rel;mp=path.with_name(path.name+".meta");md=mp.read_bytes()
    need(meta_identity(md.decode("utf-8-sig"))==(guid,False))
    for src,dst in ((path,dest),(mp,dest.with_name(dest.name+".meta"))):
        r=dst.relative_to(payload).as_posix()
        if r in files:need(files[r]==sha(src.read_bytes()));continue
        need(src.stat().st_size<=128*1024**2)
        dst.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(src,dst);h=sha(dst.read_bytes());need(h==sha(src.read_bytes()));files[r]=h
    return rel

def slot_packet(doc,owner):
    slots=normalize_texenvs(doc["m_SavedProperties"]["m_TexEnvs"],exported=True)
    result=[]
    for name,((fid,guid,kind),uv) in sorted(slots.items()):
        need(uv is not None and len(uv)==4)
        result.append(dict(name=name,guid=(owner if kind==0 and fid else guid),file_id=fid,scale=list(uv[:2]),offset=list(uv[2:])))
    return result

def prepare(a,project,root,paths,rows,materials,shader,material_keys,ix,traced,shaders,report):
    need(report["texture_export_closure_verified"] is True and report["mesh_geometry_exact"] is True and report["ordered_material_edges_exact"]==3 and report["full_physical_identity_gate"] is False)
    need([r["actual_shader_reference"] for r in report["material_shader_reference_results"]]==["exact_physical_reference","exact_engine_reference","exact_engine_reference"])
    need(all(r["source_shader_trace_exact"] and r["material_shader_trace_pointer_exact"] for r in report["material_shader_reference_results"]))
    source=tx.shader_identity(paths,rows,materials,shader);raw=tx.candidate_gate(a.candidate,a.verify,a.run_id,source)
    row=closure.select_multi(rows,materials);owner=row["scene"]
    rkeys={(23,owner,row["renderer"]),(33,owner,row["filter"]),(43,*tuple(row["mesh"]))}
    rr=cohort.selected_trace(traces.load(root/"renderer.json"),rkeys,w1=False,out=report,label="subset_renderer_trace")
    rk,fk,mk=rr[(23,owner,row["renderer"])],rr[(33,owner,row["filter"])],rr[(43,*tuple(row["mesh"]))]
    need(rk[0]==fk[0] and rk[0] in ix and mk[0] in ix)
    scene=ix[rk[0]][0];read,_=join.safe_scene_reader(scene);original=read(scene,join.LIMIT)
    docs=graph.actual_docs(project,{rk[0]:{rk[1],fk[1]}},scene_snapshot=read)
    go=graph.actual_key(docs[rk][1]["m_GameObject"],rk[0]);need(go[0]==rk[0])
    subset,observed,external,counts=reduce_scene(original,go[1],rk[1],fk[1])
    del original,docs
    old=traced((48,*shaders[1]));physical=traced((48,*shaders[0]));need(old[2]=="0" and physical[2]=="3")
    g=sha(("wm01-scene-candidate-v1:"+source["raw_sha256"]+":"+sha(raw)).encode())[:32]
    scene_guid=sha(("wm01-traced-subset-v1:"+rk[0]+":"+str(rk[1])).encode())[:32]
    need(g!=scene_guid and not {g,scene_guid}&RESERVED_META_GUIDS and not resources.file_index(project,{g,scene_guid}))
    need(not ROOT.exists());ROOT.mkdir(mode=0o700)
    payload=ROOT/"payload";payload.mkdir(mode=0o700);files={}
    mesh_path=copy_asset(project,payload,ix[mk[0]][0],mk[0],files)
    shader0_path=copy_asset(project,payload,ix[physical[1]][0],physical[1],files)
    shader_path="Assets/Wm01RecoveredSceneCandidate.shader";scene_path="Assets/Wm01TracedRendererSubset.unity"
    for rel,data in ((shader_path,raw),(shader_path+".meta",tx.meta(g)),(scene_path,subset),(scene_path+".meta",("fileFormatVersion: 2\nguid: "+scene_guid+"\nDefaultImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n").encode())):
        p=payload/rel;need(not p.exists());p.write_bytes(data);files[rel]=sha(data)
    mats=[];targets=set()
    for i,(guid,fid) in enumerate(material_keys):
        path=ix[guid][0];rel=copy_asset(project,payload,path,guid,files)
        a_bytes=path.read_bytes();b_bytes=a_bytes if i==0 else tx.patch(a_bytes,fid,old,g,guid)
        (ROOT/f"a{i}.mat").write_bytes(a_bytes);(ROOT/f"b{i}.mat").write_bytes(b_bytes)
        doc=candidate.typed_material(resources.document(path,fid,21));slots=slot_packet(doc,guid)
        for t in slots:
            if t["file_id"]:targets.add((t["guid"],t["file_id"]))
        sp=physical if i==0 else old
        mats.append(dict(ordinal=i,path=rel,guid=guid,file_id=fid,a_sha256=sha(a_bytes),b_sha256=sha(b_bytes),shader_a_guid=sp[1],shader_a_file_id=sp[0],keywords=sorted(graph.keywords(doc)),slots=slots))
    need(len(targets)==10 and sum(len(x["slots"]) for x in mats)==27)
    textures=[]
    for guid,fid in sorted(targets):
        need(guid in ix)
        rel=copy_asset(project,payload,ix[guid][0],guid,files)
        textures.append(dict(path=rel,guid=guid,file_id=fid))
    known={(g,fid,2) for g,fid in material_keys}|{(mk[0],mk[1],2),(mk[0],mk[1],3)}
    # Only the exact material and mesh external pointers of this retained scene.
    need(all(x in known for x in external) and {x[:2] for x in external}==set(material_keys)|{mk})
    chain=[dict(position=list(d["m_LocalPosition"].values()),rotation=list(d["m_LocalRotation"].values()),scale=list(d["m_LocalScale"].values())) for _,d in observed["chain"]]
    world=draw.world([(True,"",d) for _,d in observed["chain"]])
    packet=dict(run_id=a.run_id,scene=scene_path,scene_guid=scene_guid,renderer_id=rk[1],filter_id=fk[1],layer=observed["layer"],chain=chain,world=world,mesh=dict(path=mesh_path,guid=mk[0],file_id=mk[1]),candidate=dict(path=shader_path,guid=g,file_id=4800000),materials=mats,textures=textures,files=[dict(path=k,sha256=v) for k,v in sorted(files.items())])
    (ROOT/"input.json").write_text(json.dumps(packet,sort_keys=True)+"\n")
    report.update(subset_staged=True,subset_counts=counts,subset_exact_asset_files=len(files)-4,subset_textures=10,subset_materials=3,subset_meshes=1,subset_original_full_scene=False,source_candidate_same_run_exact=True)

def stage(a):
    o=dict(status="INCONCLUSIVE",phase="history",original_payload_exported=False,full_original_scene_import_verified=False,game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        history();cfg=tx.config(a.manifest,a.out,a.run_id,tool=a.tool)
        with tempfile.TemporaryFile(mode="w+",dir=a.out.parent) as quiet,contextlib.redirect_stdout(quiet),contextlib.redirect_stderr(quiet):
            private={}
            def capture(*args):
                join.capture(*args[:-1],o,transaction_hook=lambda *x:prepare(a,*x))
            tx.domain.direct.run(cfg,private,multi_geometry_hook=capture)
            need(private["source_owners_rehashed"] is True and o["final_export_input_rehashed"] is True and o["subset_staged"] is True)
        o.update(status="PREPARED_TRACED_EXPORTED_RENDERER_SUBSET",phase="complete",source_owners_rehashed=True)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason=str(e) if str(e) in ("scene_shader_transaction_contract","scene_hierarchy_contract","scene_export_join_contract") else "private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SCENE_IMPORT_STAGE "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="PREPARED_TRACED_EXPORTED_RENDERER_SUBSET" else 2
class Controls(unittest.TestCase):
    def test_list(self):
        self.assertEqual(replace_list("\n  m_Children:\n  - {fileID: 2}\n  - {fileID: 3}\n  m_Father: {fileID: 4}\n","m_Children",["{fileID: 2}"]),"\n  m_Children:\n  - {fileID: 2}\n  m_Father: {fileID: 4}\n")
        with self.assertRaises(ValueError):replace_list("  m_Father: {fileID: 4}\n","m_Children",[])
    def test_slot_packet(self):
        d={"m_SavedProperties":{"m_TexEnvs":[{"_Fixture":{"m_Texture":{"fileID":7},"m_Scale":{"x":1,"y":2},"m_Offset":{"x":0,"y":1}}}]}}
        self.assertEqual(slot_packet(d,"1"*32),[dict(name="_Fixture",guid="1"*32,file_id=7,scale=[1.,2.],offset=[0.,1.])])
    def test_history(self):history()
def main():
    p=argparse.ArgumentParser()
    for n in ("manifest","out","tool","candidate","verify"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--run-id",required=True)
    return stage(p.parse_args())
if __name__=="__main__":raise SystemExit(main())
