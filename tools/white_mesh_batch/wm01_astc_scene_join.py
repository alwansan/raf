"""Same-export scene/mesh join for the admitted four original ASTC normals.

Reuses the authenticated bounded export, exact native transaction and material
packet. Stage four reduced original scene documents, retaining renderer/filter
bytes, exact exported hierarchy, original shader trace and actual mesh/meta.
No shader restoration, Unity scene import, player draw, or full-game claim.
"""
import argparse,json,re,traceback,unittest
import yaml
from pathlib import Path
from collections import Counter
from tools.white_mesh_batch import wm01_astc_material_import as mat
from tools.white_mesh_batch import wm01_astc_normal_export_transaction as tx
from tools.white_mesh_batch import wm01_scene_import_stage as stage
from tools.white_mesh_batch import wm01_scene_export_hierarchy as hier
from tools.white_mesh_batch import wm01_first_cohort_native_normal_stage as first
from tools.white_mesh_batch import renderer_census as census
from tools.gt_original_light_hierarchy.audit import Graph
from tools.gt_top_original_renderer import probe as graph
from tools.gt_top_resource_closure import probe as resources
from tools.gt_shader_fanout import audit as fanout
from scripts.gt_particle108_local_texture_document import strict_mapping
from scripts.verify_exported_material_texture_links import RESERVED_META_GUIDS

need=tx.need;sha=tx.sha;load=tx.load
ROOT=Path("wm01-astc-scene-private")
DEPTHS=(7,9,10,10)

def history():
    mat.history()
    a=load(Path("clients/WHITE_MESH/actual-47963237651.json"));q=a["observation"]
    need(a["run_id"]==47963237651 and a["job_id"]==147130641168 and a["head_sha"]=="d9bcf123e466b55c01003031b90515de2db42c10" and a["conclusion"]=="success" and a["authored_controls"]==37)
    need(q["status"]=="OBSERVED_ORIGINAL_ASTC_MATERIAL_IMPORT_ANDROID_BUNDLE_ABA" and q["actual_editor_slots_exact"]==q["binary_slots_exact"]==108 and q["binary_native_payloads_exact"]==12 and q["android_bundles"]==3)
    need([x["name"] for x in q["rows"]]==["A","B","A_rollback"] and all(x["runtime_bump_exact"]==x["runtime_bump_exposed"]==4 for x in q["rows"]))
    need(q["rollback_bytes_exact"] is q["all_17_texture_payloads_unchanged_across_arms"] is q["unchanged_shader_redirect"] is True and q["game_runtime"] is q["original_full_scene_import"] is q["original_shader_body_restored_here"] is False)

def raw_document(body,root):
    # The fanout PPtr parser deliberately accepts canonical scalar strings,
    # not SafeLoader integers. Preserve the original lexical representation.
    data=yaml.load(body,Loader=fanout.UniqueLoader)
    need(type(data) is dict and set(data)=={root} and type(data[root]) is dict)
    return data[root]

def scene_edge_doc(d,i,cls):
    # SceneDocs.body is intentionally limited to GameObject/Transform classes.
    need(cls in (23,33) and i in d.rows)
    c,stripped,a,b=d.rows[i];need(c==cls and not stripped and 0<b-a<=4*1024**2)
    return raw_document(d.text[a:b],{23:"MeshRenderer",33:"MeshFilter"}[cls])

def material_redirect(path,guid,expected):
    raw=path.read_bytes();fid,typed=tx.selective.material_body(raw)
    need(fid==2100000)
    doc=raw_document(resources.document(path,fid,21),"Material")
    p=doc["m_Shader"];t=typed["m_Shader"]
    need(tx.join.compare_pointer(p,guid,expected)=="exact_engine_reference")
    need(type(t["fileID"]) is int and type(t["type"]) is int and (t["fileID"],t["guid"],str(t["type"]))==expected)
    return raw

def reduced(d,go,rid,fid,depth):
    observed=d.ancestry(go,rid,fid)
    need(len(observed["chain"])==depth and all(a for a,_ in observed["chain"]))
    t=d.transform(go);child=None;selected={rid,fid};updates={}
    while t:
        b=d.body(t,{4,224});owner=hier.local_id(b["m_GameObject"]);_,ids=d.components(owner)
        kept=[i for i in ids if i==t or (owner==go and i in (rid,fid))]
        need(set(kept)==({t,rid,fid} if owner==go else {t}))
        kids=[hier.local_id(k) for k in b["m_Children"]];keep=[] if child is None else [child]
        need(all(k in kids for k in keep));selected.update((owner,t))
        updates[owner]=("m_Component",["component: {fileID: "+str(i)+"}" for i in kept])
        updates[t]=("m_Children",["{fileID: "+str(i)+"}" for i in keep])
        child=t;t=hier.local_id(b["m_Father"],True)
    need(len(selected)==2*depth+2)
    chunks=["%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"];external=set()
    for i in sorted(selected,key=lambda i:d.rows[i][2]):
        c,stripped,a,b=d.rows[i];need(not stripped);body=d.text[a:b]
        if i in updates:body=stage.replace_list(body,*updates[i])
        # Scan original scalar strings, using the same canonical PPtr grammar.
        todo=[yaml.load(body,Loader=fanout.UniqueLoader)]
        while todo:
            v=todo.pop()
            if isinstance(v,dict):
                if "fileID" in v:
                    need(set(v) in ({"fileID"},{"fileID","guid","type"}))
                    n=fanout.integer(v["fileID"]);g=v.get("guid","0"*32);k=fanout.integer(v.get("type","0"))
                    need(type(g) is str and re.fullmatch("[0-9a-fA-F]{32}",g))
                    if g=="0"*32:need(k==0 and (n==0 or n in selected))
                    else:need(n!=0);external.add((g.lower(),n,k))
                else:todo.extend(v.values())
            elif isinstance(v,list):todo.extend(v)
        chunks.append(f"--- !u!{c} &{i}"+body+("" if body.endswith("\n") else "\n"))
    raw="".join(chunks).encode();need(len(raw)<=4*1024**2)
    after=hier.SceneDocs(raw);need(set(after.rows)==selected and after.ancestry(go,rid,fid)==observed)
    for i in (rid,fid):
        x,y=after.rows[i],d.rows[i];need(after.text[x[2]:x[3]]==d.text[y[2]:y[3]])
    return raw,observed,external

def capture(a,source,chosen,progress):
    progress.update(phase="same_instance",completed_cases=0)
    plan=load(tx.ROOT/"plan.json");w,b,t=(load(tx.ROOT/n) for n in ("w1.json","b02.json","renderer.json"))
    need(plan["run_id"]==a.run_id and all(q["export_instance"]==plan["export_instance"] and q["schema_version"]==1 for q in (w,b,t)))
    snap=tx.transfer.inventory(tx.PROJECT);need(plan["inventory_sha"]==sha(json.dumps([snap[0],sorted(snap[1])],sort_keys=True,separators=(",",":")).encode()))
    progress["phase"]="renderer_trace"
    keys={(cl,c["row"]["scene"],c["row"][n]) for c in chosen for cl,n in ((23,"renderer"),(33,"filter"))}|{(43,*c["mesh"]) for c in chosen}
    rt,stats=tx.prior.trace_targets(t,keys)
    progress.update(trace_requested=len(keys),trace_matched=len(rt),trace_counts={k:stats.get(k,0) for k in ("missing","ambiguous","nonphysical_or_invalid","unique_physical","alias_rejected")})
    need(len(keys)==len(rt)==12 and stats.get("unique_physical")==12 and not stats.get("alias_rejected"))
    progress["phase"]="original_shader_trace"
    shader_keys={source.resolve(c["material"][0],source.obj(c["material"],"Material").read_typetree(check_read=False)["m_Shader"]) for c in chosen}
    need(len(shader_keys)==1 and None not in shader_keys);sk=next(iter(shader_keys))
    mkeys={(21,*c["material"]) for c in chosen};mt=tx.join.inspect_targets(w,mkeys|{(48,*sk)})
    sp=mt[(48,*sk)][1];need(sp is not None and mt[(48,*sk)][0]["classification"]=="engine_redirect")
    shader_hash=sha(source.obj(sk,"Shader").get_raw_data())
    progress["phase"]="texture_trace"
    tex=tx.join.physical_texture_trace(w,{(28,*k) for c in chosen for k in c["textures"]})
    need(len(tex)==len(set(tex.values()))==13)
    ix=resources.file_index(tx.PROJECT,{x[0] for x in rt.values()}|{p[1] for p in tex.values()})
    progress.update(phase="texture_top",texture_trace_count=len(tex),texture_top_passed=0)
    for k,p in sorted(tex.items()):
        fid,g,kind=p;need(g in ix)
        q=resources.texture_check(source,k[1:],ix[g][0],ix[g][1],fid,int(kind),semantic_observation=True)
        status=q["source_declared_export_semantics"]["status"]
        progress["texture_last_semantics"]=status if status in ("RAW_MATCH","SOURCE_DECLARED_UNPACK_MATCH","RAW_MISMATCH_TRANSFORM_NOT_ADMITTED","SOURCE_DECLARED_UNPACK_MISMATCH","UNPROVEN") else "other"
        need(status in ("RAW_MATCH","SOURCE_DECLARED_UNPACK_MATCH"))
        progress["texture_top_passed"]+=1
    progress["phase"]="private_scene_namespace"
    need(not ROOT.exists());ROOT.mkdir(mode=0o700);payload=ROOT/"payload";payload.mkdir(mode=0o700)
    occupied=set(tx.transfer.meta_index(tx.PROJECT,*snap));files={};rows=[];scenes={};sources={};fresh=set()
    for i,c in enumerate(chosen):
        progress.update(phase="material_trace",case_index=i)
        r=c["row"];m=plan["rows"][i];mk=(21,*c["material"]);mm=(m["material_guid"],2100000)
        need(m["case_index"]==i and census.export_key(mt[mk][1])==mm)
        tr=mt[mk][2];need(tr is not None and graph.identity(tr["shader_source"])==sk and graph.pointer(tr["shader_export"])==sp)
        raw_mat=material_redirect(tx.transfer.path(tx.PROJECT,m["material"]),mm[0],sp)
        need(sha(raw_mat)==m["material_sha"])
        progress["phase"]="renderer_filter_trace"
        rr=rt[(23,r["scene"],r["renderer"])];ff=rt[(33,r["scene"],r["filter"])];me=rt[(43,*c["mesh"])]
        need(rr[0]==ff[0] and rr[0] in ix and me[0] in ix)
        progress["phase"]="scene_document_index"
        if rr[0] not in scenes:
            p=ix[rr[0]][0];reader,_=tx.join.safe_scene_reader(p);scenes[rr[0]]=hier.SceneDocs(reader(p,tx.join.LIMIT))
        progress["phase"]="actual_renderer_edges"
        d=scenes[rr[0]];rd=scene_edge_doc(d,rr[1],23);fd=scene_edge_doc(d,ff[1],33)
        need(tx.join.cohort.scene_enabled(rd["m_Enabled"]))
        go=graph.actual_key(rd["m_GameObject"],rr[0]);need(go[0]==rr[0] and go==graph.actual_key(fd["m_GameObject"],ff[0]) and graph.actual_key(fd["m_Mesh"],ff[0])==me)
        need(len(rd["m_Materials"])==1 and tx.join.compare_pointer(rd["m_Materials"][0],rr[0],mt[mk][1])=="exact_physical_reference")
        progress["phase"]="mesh_geometry"
        mq=resources.mesh_check(source,c["mesh"],ix[me[0]][0],me[1]);progress.update(geometry_fields=mq["geometry_fields"],matched_geometry_fields=mq["matched_geometry_fields"])
        need(mq["status"]=="MATCH" and mq["geometry_fields"]==mq["matched_geometry_fields"]==10)
        progress["phase"]="source_hierarchy"
        if r["scene"] not in sources:sources[r["scene"]]=Graph(list(source.file(r["scene"]).objects.values()))
        orig=first.source_sample_chain(sources[r["scene"]],r["renderer"],r["filter"])
        progress["phase"]="reduce_scene"
        raw,h,external=reduced(d,go[1],rr[1],ff[1],DEPTHS[i])
        progress["phase"]="hierarchy_comparison"
        compare=hier.compare(orig,h)
        progress["hierarchy_checks"]={k:compare[k] for k in ("depth_exact","active_hierarchy_exact","layer_exact","world_matrix_within_tolerance")}
        need(all(progress["hierarchy_checks"].values()))
        progress.update(phase="external_closure",external_pointer_count=len(external),external_target_count=len({v[:2] for v in external}),expected_target_count=len({mm,me}),unexpected_target_count=len({v[:2] for v in external}-{mm,me}))
        need({v[:2] for v in external}=={mm,me} and all(v[2] in (2,3) for v in external))
        progress["phase"]="stage_mesh_scene"
        mesh=stage.copy_asset(tx.PROJECT,payload,ix[me[0]][0],me[0],files)
        sg=sha(("wm01-astc-scene:"+a.run_id+":"+str(i)+":"+rr[0]+":"+str(rr[1])).encode())[:32]
        need(sg not in occupied|fresh|set(RESERVED_META_GUIDS));fresh.add(sg)
        scene=f"Assets/Wm01AstcScene{i}.unity"
        meta=("fileFormatVersion: 2\nguid: "+sg+"\nDefaultImporter:\n  externalObjects: {}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n").encode()
        for rel,body in ((scene,raw),(scene+".meta",meta)):
            path=payload/rel;need(not path.exists());path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(body);files[rel]=sha(body)
        rows.append(dict(case_index=i,material_guid=mm[0],material_sha=m["material_sha"],scene=scene,scene_guid=sg,mesh=mesh,mesh_guid=me[0],mesh_file_id=me[1],renderer_id=rr[1],filter_id=ff[1],go_id=go[1],depth=DEPTHS[i],layer=h["layer"],exported_chain=h["chain"],local_vectors_exact=compare["local_trs_vectors_exact"],local_vectors_expected=compare["local_trs_vectors_expected"]))
        progress["completed_cases"]=len(rows)
    progress["phase"]="inventory_recheck"
    need(len(rows)==len(fresh)==4 and len(files)==16 and tx.transfer.inventory(tx.PROJECT)==snap)
    (ROOT/"scene-plan.json").write_text(json.dumps(dict(run_id=a.run_id,export_instance=plan["export_instance"],shader_source_sha256=shader_hash,shader_source=list(sk),shader_redirect=list(sp),rows=rows,files=files),sort_keys=True)+"\n")
    return dict(same_instance_scene_join=True,scene_graphs_exact=4,mesh_geometry_exact=40,texture_top_exact=13,source_shader_trace_exact=4,source_world_within_tolerance=4,retained_scene_documents=sum(2*d+2 for d in DEPTHS),reduced_scene_files=16,local_vectors_exact=[x["local_vectors_exact"] for x in rows],local_vectors_expected=[3*d for d in DEPTHS])

def source(a):
    history();old=tx.identity_plan;extra={};progress=dict(phase="before_export_hook",completed_cases=0)
    def hook(cfg,src,chosen):
        progress["phase"]="existing_identity_plan"
        try:
            q=old(cfg,src,chosen);extra.update(capture(cfg,src,chosen,progress));progress["phase"]="complete";return q
        except Exception as e:
            # Never serialize exception text, object identifiers, original paths, or locals.
            progress["failure_type"]=type(e).__name__ if type(e).__name__ in ("ValueError","KeyError","TypeError","AttributeError","OSError","RuntimeError","IndexError","Blocked") else "other"
            own=[f for f in traceback.extract_tb(e.__traceback__) if Path(f.filename).name==Path(__file__).name]
            progress["authored_stack_lines"]=[f.lineno for f in own][-5:]
            raise
    tx.identity_plan=hook
    try:rc=tx.source(a)
    finally:tx.identity_plan=old
    if rc:
        q=load(a.out);q["scene_join_diagnostic"]=progress
        a.out.write_text(json.dumps(q,sort_keys=True)+"\n")
        print("WM01_ASTC_SCENE_DIAGNOSTIC "+json.dumps(progress,sort_keys=True));return rc
    q=load(a.out);need(q["source_owners_rehashed"] and q["new_sample_input_rehashed"] and extra["same_instance_scene_join"])
    q.update(extra);q["scene_join_diagnostic"]=progress;a.out.write_text(json.dumps(q,sort_keys=True)+"\n");print("WM01_ASTC_SCENE_SOURCE "+json.dumps(q,sort_keys=True));return 0

def packet_join(scene,material,plan,run):
    need(scene["run_id"]==material["run_id"]==plan["run_id"]==run and scene["export_instance"]==plan["export_instance"])
    need(len(scene["rows"])==len(material["materials"])==len(plan["rows"])==4)
    for i,(r,m,p) in enumerate(zip(scene["rows"],material["materials"],plan["rows"],strict=True)):
        need(r["case_index"]==m["case_index"]==p["case_index"]==i and r["material_guid"]==m["guid"]==p["material_guid"] and r["material_sha"]==m["a_sha256"]==p["material_sha"])
        need([m["shader_file_id"],m["shader_guid"],"0"]==scene["shader_redirect"])
        need([v for v in m["a_slots"] if v["name"]!="_BumpMap"]==[v for v in m["b_slots"] if v["name"]!="_BumpMap"])
        a,b=[next(v for v in m[k] if v["name"]=="_BumpMap") for k in ("a_slots","b_slots")]
        need(a["guid"]==p["texture_guid"] and b["guid"]==m["normal"]["guid"] and a["file_id"]==b["file_id"]==2800000 and a["scale"]==b["scale"] and a["offset"]==b["offset"])
    need(len({r["scene_guid"] for r in scene["rows"]}|{r["mesh_guid"] for r in scene["rows"]}|{m["normal"]["guid"] for m in material["materials"]}|{m["guid"] for m in material["materials"]}|{x["guid"] for x in material["textures"]})==29)

def verify(a):
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,original_full_scene_import=False,unity_scene_import=False,original_shader_body_restored_here=False,full_game_fanout_verified=False,production_modified=False,physical_phone=False,original_payload_exported=False,XAPK=False)
    try:
        history();s=load(a.scope);v=load(a.material_stage)
        need(s["same_instance_scene_join"] and s["new_sample_input_rehashed"] and s["source_owners_rehashed"] and s["scene_graphs_exact"]==4 and s["mesh_geometry_exact"]==40 and s["texture_top_exact"]==13 and v["status"]=="PREPARED_ORIGINAL_ASTC_MATERIAL_IMPORT_ABA" and v["exact_transfer_replayed"])
        o["phase"]="join";scene=load(ROOT/"scene-plan.json");material=load(mat.ROOT/"input.json");plan=load(tx.ROOT/"plan.json")
        packet_join(scene,material,plan,a.run_id)
        need(len(scene["files"])==16 and len(material["files"])==42)
        need(not (set(scene["files"])&{f["path"] for f in material["files"]}))
        for rel,h in scene["files"].items():need(sha(tx.transfer.path(ROOT/"payload",rel).read_bytes())==h)
        for f in material["files"]:need(sha(tx.transfer.path(mat.ROOT/"payload",f["path"]).read_bytes())==f["sha256"])
        for r,m in zip(scene["rows"],material["materials"],strict=True):
            d=hier.SceneDocs(tx.transfer.path(ROOT/"payload",r["scene"]).read_bytes())
            rd=scene_edge_doc(d,r["renderer_id"],23);fd=scene_edge_doc(d,r["filter_id"],33)
            need(len(rd["m_Materials"])==1 and graph.actual_key(rd["m_Materials"][0],r["scene_guid"])==(m["guid"],2100000) and graph.actual_key(fd["m_Mesh"],r["scene_guid"])==(r["mesh_guid"],r["mesh_file_id"]))
            need(d.ancestry(r["go_id"],r["renderer_id"],r["filter_id"])==dict(layer=r["layer"],chain=[(a,b) for a,b in r["exported_chain"]]))
        o.update(status="PREPARED_SAME_EXPORT_ASTC_REDUCED_SCENE_ABA",phase="complete",scene_graphs_exact=4,mesh_geometry_fields_exact=40,source_texture_top_exact=13,original_shader_redirect_trace_exact=4,private_files=58,scene_documents=s["retained_scene_documents"],original_materials=4,selected_native_assets=4,private_source_rehashed=True)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_ASTC_SCENE_JOIN "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith("PREPARED_") else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_packet(self):
        rs=[];ms=[];ps=[];ts=[]
        for i in range(4):
            g=lambda j:f"{j:032x}"
            a=dict(name="_BumpMap",guid=g(20+i),file_id=2800000,scale=[1,1],offset=[0,0]);b=dict(a,guid=g(30+i))
            rs.append(dict(case_index=i,material_guid=g(i+1),material_sha="x",scene_guid=g(40+i),mesh_guid=g(50+i)))
            ms.append(dict(case_index=i,guid=g(i+1),a_sha256="x",shader_file_id=46,shader_guid=g(99),a_slots=[a],b_slots=[b],normal=dict(guid=g(30+i))))
            ps.append(dict(case_index=i,material_guid=g(i+1),material_sha="x",texture_guid=g(20+i)))
        ts=[dict(guid=g(j)) for j in range(100,113)]
        s=dict(run_id="r",export_instance="e",rows=rs,shader_redirect=[46,g(99),"0"]);m=dict(run_id="r",materials=ms,textures=ts);p=dict(run_id="r",export_instance="e",rows=ps)
        packet_join(s,m,p,"r")
        with self.assertRaises(ValueError):packet_join(dict(s,export_instance="wrong"),m,p,"r")
        ms[0]["b_slots"][0]["guid"]=g(88)
        with self.assertRaises(ValueError):packet_join(s,m,p,"r")
    def test_failed_history_scope(self):
        a=load(Path("clients/WHITE_MESH/actual-47966072121.json"))
        self.assertEqual((a["run_id"],a["conclusion"],a["observation"]["failure_type"]),(47966072121,"failure","ValueError"))
        self.assertFalse(a["observation"]["exact_scene_subphase_observed"])
    def test_material_redirect_scalar_representation(self):
        import tempfile
        from tools.white_mesh_batch.wm01_astc_selective_binding import fixture
        builtin=sorted(fanout.registry.BUILTIN)[0];owner="a"*32
        expected=(46,builtin,"0")
        ptr="{fileID: 46, guid: "+builtin+", type: 0}"
        raw=fixture().replace(b"Material:\n",("Material:\n  m_Shader: "+ptr+"\n").encode())
        _,typed=tx.selective.material_body(raw)
        self.assertEqual(type(typed["m_Shader"]["fileID"]),int)
        self.assertNotEqual(tx.join.compare_pointer(typed["m_Shader"],owner,expected),"exact_engine_reference")
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"fixture.mat";p.write_bytes(raw)
            self.assertEqual(material_redirect(p,owner,expected),raw)
            with self.assertRaises(ValueError):material_redirect(p,owner,(47,builtin,"0"))
            p.write_bytes(raw.replace(b"type: 0",b"type: 3"))
            with self.assertRaises(ValueError):material_redirect(p,owner,expected)
    def test_scene_edges_and_reduction(self):
        g="a"*32;m="b"*32;owner="c"*32
        raw=("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"
             "--- !u!1 &1\nGameObject:\n  m_Component:\n  - component: {fileID: 2}\n  - component: {fileID: 3}\n  - component: {fileID: 4}\n  - component: {fileID: 5}\n  m_Layer: 0\n  m_IsActive: 1\n"
             "--- !u!4 &2\nTransform:\n  m_GameObject: {fileID: 1}\n  m_LocalPosition: {x: 0, y: 0, z: 0}\n  m_LocalRotation: {x: 0, y: 0, z: 0, w: 1}\n  m_LocalScale: {x: 1, y: 1, z: 1}\n  m_Children: []\n  m_Father: {fileID: 0}\n"
             "--- !u!23 &3\nMeshRenderer:\n  m_GameObject: {fileID: 1}\n  m_Enabled: 1\n  m_Materials:\n  - {fileID: 2100000, guid: "+m+", type: 2}\n"
             "--- !u!33 &4\nMeshFilter:\n  m_GameObject: {fileID: 1}\n  m_Mesh: {fileID: 4300000, guid: "+g+", type: 2}\n"
             "--- !u!114 &5\nMonoBehaviour:\n  m_GameObject: {fileID: 1}\n").encode()
        d=hier.SceneDocs(raw)
        rd=scene_edge_doc(d,3,23);fd=scene_edge_doc(d,4,33)
        self.assertEqual(graph.actual_key(rd["m_GameObject"],owner),(owner,1))
        self.assertEqual(graph.actual_key(rd["m_Materials"][0],owner),(m,2100000))
        self.assertEqual(graph.actual_key(fd["m_Mesh"],owner),(g,4300000))
        with self.assertRaises(ValueError):scene_edge_doc(d,3,33)
        with self.assertRaises(ValueError):d.body(3,{23})
        subset,h,external=reduced(d,1,3,4,1)
        self.assertEqual(external,{(m,2100000,2),(g,4300000,2)})
        self.assertEqual(set(hier.SceneDocs(subset).rows),{1,2,3,4})
        self.assertEqual(h,d.ancestry(1,3,4))
        with self.assertRaises(ValueError):reduced(d,1,3,4,2)
    def test_diagnostic_history(self):
        q=load(Path("clients/WHITE_MESH/actual-47967118079.json"))["observation"]["diagnostic"]
        self.assertEqual((q["phase"],q["authored_stack_lines"][-1],q["trace_matched"],q["texture_top_passed"]),("material_trace",109,12,13))
    def test_reduced_source_guards(self):
        import inspect
        s=inspect.getsource(reduced);self.assertIn("after.ancestry",s);self.assertIn("n in selected",s);self.assertIn("2*depth+2",s)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("source","verify"))
    for n in ("manifest","tool","scope","material-stage","out"):p.add_argument("--"+n,type=Path)
    p.add_argument("--run-id",required=True);a=p.parse_args()
    return source(a) if a.mode=="source" else verify(a)
if __name__=="__main__":raise SystemExit(main())
