"""Build/verify actual Android streamed scene bundles of the traced export subset.
No original asset bytes, private shader keys or source IDs are published.
A built bundle is not an Android execution or full original scene proof.
"""
import argparse,collections,json,subprocess,unittest
from pathlib import Path,PurePosixPath
from tools.white_mesh_batch import wm01_scene_import_stage as stage
from tools.white_mesh_batch import wm01_scene_import_verify as importer
from tools.white_mesh_batch import wm01_scene_shader_transaction as tx
from tools.white_mesh_batch import wm01_integrated_original_routes as ir
from tools.white_mesh_batch.bundle_material_refs import signed_pptr,bundle_texenvs,uv_bits
from tools.white_mesh_batch.d_android_native_bundle import numeric_values,serialized_container
from tools.gt_top_original_renderer import probe as graph
from scripts import gt_verify_original_mesh_export as geo
need=tx.need;load=tx.load;sha=tx.sha
ROOT=stage.ROOT;NAMES=("A","B","A_rollback")
def history():
    stage.history()
    a=load(Path("clients/WHITE_MESH/actual-47525565624.json"));q=a["observation"]
    need(a["run_id"]==47525565624 and a["job_id"]==145691238363 and a["head_sha"]=="6b57dcbce27b34a45b5666935a40259b18165c43" and a["conclusion"]=="success")
    need(q["status"]=="OBSERVED_TRACED_RENDERER_SUBSET_EDITOR_IMPORT_ABA" and q["actual_editor_child_exit"]==0 and q["rollback_bytes_exact"] is True and q["private_payload_unchanged"] is True and q["actual_material_shader_aba_verified"] is True)
    need([x["name"] for x in q["arms"]]==list(NAMES) and all(importer.admit(x) for x in q["arms"]))
    need(a["stage"]["subset_counts"]=={"pruned_child_edges":32,"pruned_components":5,"renderer_filter_yaml_exact":True,"scene_documents":12} and a["stage"]["subset_exact_asset_files"]==30)
def stage_editor(project):
    history()
    path=Path("tools/white_mesh_batch/Wm01SceneImportProbe.cs")
    raw=path.read_bytes()
    import hashlib
    need(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()=="3c3d0b1605d5e2640b944ab84e7587c7727bb7ad")
    s=raw.decode()
    def replace(old,new):
        nonlocal s
        need(s.count(old)==1);s=s.replace(old,new)
    replace('     for(int i=0;i<3;i++){\n       bool b=i==1;string name=i==0?"A":b?"B":"A_rollback";','     Wm01SceneBundleProbe.Begin(q,root);\n     for(int i=0;i<3;i++){\n       bool b=i==1;string name=i==0?"A":b?"B":"A_rollback";')
    replace('       Observe(q,project,arm,b);','       Observe(q,project,arm,b);\n       Need(Admit(arm));Wm01SceneBundleProbe.Build(q,project,root,name,b,()=>Tracked(q,project,b));')
    replace('     Need(arms.Count==3&&arms.All(Admit));r.complete=true;','     Need(arms.Count==3&&arms.All(Admit));Wm01SceneBundleProbe.Finish(root);r.complete=true;')
    d=project/"Assets/Editor";need(d.is_dir());(d/"Wm01SceneImportProbe.cs").write_text(s)
    for n in ("Wm01SceneBundleProbe.cs","Wm01IntegratedOriginalBuild.cs"):
        (d/n).write_bytes((path.parent/n).read_bytes())
def basename(s):return PurePosixPath(s.replace("\\","/")).name
class Resolver:
    def __init__(self,objects):
        self.files={}
        for o in objects:
            n=basename(o.assets_file.name).casefold()
            need(n and (n not in self.files or self.files[n] is o.assets_file))
            self.files[n]=o.assets_file
    def ptr(self,o,p,typ,engine=False):
        fid,pid=signed_pptr(p)
        if not pid:return None
        f=o.assets_file
        if fid:
            need(fid<=len(f.externals));n=basename(f.externals[fid-1].path).casefold()
            if n not in self.files:
                need(engine and n in ("unity_builtin_extra","unity default resources"))
                return ("engine_external",n,pid)
            f=self.files[n]
        t=f.objects.get(pid);need(t is not None and t.type.name==typ);return t
def objkey(o):return (id(o.assets_file),o.path_id)
def shader_name(o):
    return o.read_typetree()["m_ParsedForm"]["m_Name"]
def mesh_geometry(o):
    from UnityPy.helpers.ResourceReader import get_resource_data
    t=o.read_typetree();v=t["m_VertexData"];p=geo.source_byte_array(v["m_DataSize"]);d=t["m_StreamData"]
    if d["size"]:
        z=bytes(get_resource_data(d["path"],o.assets_file,d["offset"],d["size"]))
        need(len(z)==d["size"] and (not p or p==z));p=z
    return geo.geometry(t,p,geo.source_byte_array(t["m_IndexBuffer"]))
def texture_sig(o):
    t=o.read_typetree(check_read=False);raw=bytes(o.read().get_image_data())
    need(0<len(raw)<=128*1024**2)
    return (t["m_Width"],t["m_Height"],t["m_MipCount"],t["m_TextureFormat"],len(raw),sha(raw))
def hierarchy_check(r,mr,mt,q):
    go=r.ptr(mr,mt["m_GameObject"],"GameObject");need(go is not None)
    g=go.read_typetree();layer=g["m_Layer"];seen=set();chain=[];child=None
    while go is not None:
        need(objkey(go) not in seen and len(chain)<256);seen.add(objkey(go))
        d=go.read_typetree();need(d["m_IsActive"] in (True,1))
        components=[]
        for c in d["m_Component"]:
            # Actual component pointer is resolved by its class from the file.
            p=c["component"];fid,pid=signed_pptr(p);need(fid==0 and pid in go.assets_file.objects)
            components.append(go.assets_file.objects[pid])
        ts=[x for x in components if x.type.name in ("Transform","RectTransform")];need(len(ts)==1)
        t=ts[0];body=t.read_typetree()
        need(objkey(r.ptr(t,body["m_GameObject"],"GameObject"))==objkey(go))
        if child is not None:need(any(objkey(r.ptr(t,k,"Transform"))==child for k in body["m_Children"]))
        vals=[]
        for n,keys in stage.hierarchy.FIELDS:
            vals.append([stage.hierarchy.f32(body[n][k]) for k in keys])
        chain.append(vals);child=objkey(t)
        f=r.ptr(t,body["m_Father"],"Transform")
        go=None if f is None else r.ptr(f,f.read_typetree()["m_GameObject"],"GameObject")
    expected=[[z["position"],z["rotation"],z["scale"]] for z in q["chain"]]
    need(layer==q["layer"] and len(chain)==len(expected)==5)
    same=sum(a==b for x,y in zip(chain,expected,strict=True) for a,b in zip(x,y,strict=True))
    return chain,same
def read_arm(path,q,build,ordinal,report):
    import UnityPy
    data=path.read_bytes();need(0<len(data)==build["bytes"]<=256*1024**2 and sha(data)==build["sha256"])
    report["bundle_bytes"]=len(data)
    env=UnityPy.load(data);objects=list(env.objects);need(0<len(objects)<=5000)
    r=Resolver(objects);owners=[x for x in objects if x.type.name=="AssetBundle"]
    need(len(owners)>=1)
    scene_rows=0
    for o in owners:
        t=o.read_typetree();rows=t.get("m_Container",[])
        for x in rows:
            name=x[0] if isinstance(x,(list,tuple)) else x.get("first",x.get("m_First"))
            if isinstance(name,str) and name.casefold()==q["scene"].casefold():scene_rows+=1
    report["serialized_scene_path_matches"]=scene_rows
    need(scene_rows>=1)
    rr=[x for x in objects if x.type.name=="MeshRenderer"];ff=[x for x in objects if x.type.name=="MeshFilter"]
    need(len(rr)==len(ff)==1)
    mr,mf=rr[0],ff[0];mt=mr.read_typetree();ft=mf.read_typetree()
    need(mt["m_Enabled"] in (True,1) and objkey(r.ptr(mr,mt["m_GameObject"],"GameObject"))==objkey(r.ptr(mf,ft["m_GameObject"],"GameObject")))
    report["serialized_renderer_filter_owner_exact"]=True
    chain,same=hierarchy_check(r,mr,mt,q);report.update(hierarchy_depth=5,exported_chain_vectors_exact=same)
    mesh=r.ptr(mf,ft["m_Mesh"],"Mesh");g=mesh_geometry(mesh)
    need(g["vertex_count"]==26310 and [x["indexCount"] for x in mesh.read_typetree()["m_SubMeshes"]]==[6234,96480,4032])
    report["geometry_counts_exact"]=True
    from tools.gt_distinct_rank_candidate import audit as candidate
    mats=[r.ptr(mr,p,"Material") for p in mt["m_Materials"]];need(len(mats)==3 and len(set(map(objkey,mats)))==3)
    report["ordered_material_rows"]=3
    target_by_source={};source_by_target={};textures={};numeric=[];shader_keys=[];shader_object=None;material_stats=[]
    report["material_rows"]=material_stats
    for i,(o,row) in enumerate(zip(mats,q["materials"],strict=True)):
        t=o.read_typetree();s=r.ptr(o,t["m_Shader"],"Shader",engine=True)
        z=dict(ordinal=i,shader_class="unproved",shader_identity_exact=False,keywords_exact=False,numeric_exact=False,uv_exact=0,null_exact=0,nonnull_exact=0)
        material_stats.append(z)
        if isinstance(s,tuple):
            z["shader_class"]="engine_external";z["shader_identity_exact"]=ordinal!=1 and i>0 and s[2]==row["shader_a_file_id"]
            shader_keys.append(s)
        elif s is not None:
            n=shader_name(s);z["shader_class"]="packaged_shader";z["shader_identity_exact"]=n==build["shader_names"][i]
            shader_keys.append((z["shader_class"],n))
            if ordinal==1 and i>0:
                need(n=="Hidden/WM01/IntegratedOriginalRoutes" and (shader_object is None or objkey(shader_object)==objkey(s)));shader_object=s
        else:shader_keys.append(None)
        z["keywords_exact"]=sorted(graph.keywords(t))==row["keywords"]
        before=tx.material_doc((ROOT/f"a{i}.mat").read_bytes(),row["file_id"])
        # Typed scalar values are parsed independently from the saved material YAML.
        from scripts.gt_particle108_local_texture_document import strict_mapping
        raw=(ROOT/f"a{i}.mat").read_text(encoding="utf-8-sig")
        head=next(x for x in raw.splitlines() if x.startswith("--- !u!21 "))
        typed=strict_mapping(raw[raw.index(head)+len(head):])["Material"]
        nv=numeric_values(t,exported=False);numeric.append(nv)
        z["numeric_exact"]=nv==numeric_values(typed,exported=True)
        slots=bundle_texenvs(t["m_SavedProperties"]["m_TexEnvs"]);expected={v["name"]:v for v in row["slots"]}
        z["slot_population_exact"]=set(slots)==set(expected)
        for k in set(slots)&set(expected):
            pp,uv=slots[k];x=expected[k]
            z["uv_exact"]+=uv_bits(uv)==uv_bits(x["scale"]+x["offset"])
            tex=r.ptr(o,dict(m_FileID=pp[0],m_PathID=pp[1]),"Texture2D")
            if not x["file_id"]:
                z["null_exact"]+=tex is None;continue
            if tex is None:continue
            sk=(x["guid"],x["file_id"]);tk=objkey(tex)
            need(target_by_source.get(sk,tk)==tk and source_by_target.get(tk,sk)==sk)
            target_by_source[sk]=tk;source_by_target[tk]=sk
            if sk not in textures:textures[sk]=texture_sig(tex)
            z["nonnull_exact"]+=1
    report.update(texture_target_partition=len(textures),uv_exact=sum(x["uv_exact"] for x in material_stats),null_exact=sum(x["null_exact"] for x in material_stats),nonnull_exact=sum(x["nonnull_exact"] for x in material_stats),shader_identity_rows=sum(x["shader_identity_exact"] for x in material_stats),saved_keywords_rows=sum(x["keywords_exact"] for x in material_stats),numeric_rows=sum(x["numeric_exact"] for x in material_stats))
    need(len(textures)==10 and len(target_by_source)==len(source_by_target)==10 and all(z["slot_population_exact"] for z in material_stats))
    report["binary_slot_gate"]=report["uv_exact"]==27 and report["null_exact"]==17 and report["nonnull_exact"]==10 and report["shader_identity_rows"]==report["saved_keywords_rows"]==report["numeric_rows"]==3
    return dict(mesh=g,chain=chain,textures=textures,numeric=numeric,shader_keys=shader_keys),None if shader_object is None else shader_object.read_typetree()
def catalog(tree,packet,decoder,*,expected_counts=None):
    from scripts.w1_recover_graphics_programs import decoded_platforms,records
    from scripts.w1_recover_depth_passes import stage_variants
    from scripts.gt_verify_921_shader_bundle import unity_vulkan_modules,spirv_execution_models
    from tools.white_mesh_batch.wm01_android_layer_canary import validate
    if expected_counts is None:expected_counts=ir.cover.COUNTS
    need(len(packet["lanes"])==len(expected_counts)==7 and all(type(n) is int and 0<n<=1024 for n in expected_counts))
    need(list(tree["platforms"])==[18]);z=tree["m_ParsedForm"]
    need(z["m_Name"]==packet["name"] and ir.layout.packed(z["m_PropInfo"]["m_Props"])==ir.layout.packed(packet["properties"]))
    need([len(x["m_Passes"]) for x in z["m_SubShaders"]]==[x["count"] for x in packet["subshaders"]])
    (platform,seg),=list(decoded_platforms(tree));need(platform==18);entries=records(seg);cache={};result={}
    def project(x,t):
        d=collections.defaultdict(set)
        for k,indices in t.items():d[ir.strip.projected(x,k)].update(indices)
        return d
    def pair(indices):
        sets={0:set(),4:set()}
        for i in indices:
            if i not in cache:
                r=[]
                for raw in unity_vulkan_modules(entries[i][1]):
                    if raw[:4]==b"LOMS":
                        p=subprocess.run([str(decoder)],input=raw,capture_output=True,timeout=15);need(p.returncode==0);raw=p.stdout
                    models=spirv_execution_models(raw);need(models in ({0},{4}) and 20<=len(raw)<=2*1024**2)
                    m=next(iter(models));validate(raw,m);r.append((m,sha(raw)))
                need(r);cache[i]=r
            for m,h in cache[i]:sets[m].add(h)
        return (next(iter(sets[0])),next(iter(sets[4]))) if len(sets[0])==len(sets[4])==1 else None
    for i,x in enumerate(packet["lanes"]):
        p=z["m_SubShaders"][x["subshader"]]["m_Passes"][x["local_pass"]]
        v=ir.base.lookup(stage_variants(p["progVertex"]),z["m_KeywordNames"],entries)
        f=ir.base.lookup(stage_variants(p["progFragment"]),z["m_KeywordNames"],entries) or v
        v,f=project(x,v),project(x,f)
        want={frozenset(k["keywords"]) for k in x["variants"]}
        for k in set(v)|set(f):
            result[(i,tuple(sorted(k)))]=pair(v[k]|f[k]) if k in v and k in f else None
        need(len(want)==expected_counts[i])
    return result
def verify(a):
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,original_payload_exported=False,full_original_scene_import_verified=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        history()
        s=load(a.import_receipt);need(s["status"]=="OBSERVED_TRACED_RENDERER_SUBSET_EDITOR_IMPORT_ABA" and s["rollback_bytes_exact"] is True and all(importer.admit(x) for x in s["arms"]))
        q=load(ROOT/"input.json");b=load(ROOT/"scene-bundle-build.json")
        need(q["run_id"]==b["run_id"]==a.run_id and b["input_sha256"]==sha((ROOT/"input.json").read_bytes()) and b["complete"] is True and [x["name"] for x in b["arms"]]==list(NAMES))
        need(all(x["built"] and x["manifest_no_external_bundles"] and x["tracked_before"] and x["tracked_after"] and x["compiler_errors"]==x["unexpected_dependencies"]==0 for x in b["arms"]))
        o["editor_scene_bundles_built"]=3;o["arms"]=[];measured=[];bshader=None
        for i,n in enumerate(NAMES):
            o["phase"]="binary_arm_"+n;row={"name":n};o["arms"].append(row)
            z,sh=read_arm(ROOT/"scene-bundles"/n/"wm01-traced-scene",q,b["arms"][i],i,row);measured.append(z)
            if i==1:bshader=sh
            else:need(sh is None)
        o["phase"]="binary_ABA_comparison"
        o.update(rollback_binary_graph_exact=measured[0]==measured[2],mesh_geometry_fields_exact_across_arms=measured[0]["mesh"]==measured[1]["mesh"]==measured[2]["mesh"],texture_payloads_exact_across_arms=measured[0]["textures"]==measured[1]["textures"]==measured[2]["textures"],numeric_materials_exact_across_arms=measured[0]["numeric"]==measured[1]["numeric"]==measured[2]["numeric"],hierarchy_exact_across_arms=measured[0]["chain"]==measured[1]["chain"]==measured[2]["chain"],slot0_shader_class_exact_across_arms=measured[0]["shader_keys"][0]==measured[1]["shader_keys"][0]==measured[2]["shader_keys"][0])
        o["phase"]="candidate_scene_module_catalog"
        import UnityPy
        p=ir.P;packet=load(p/"input.json");raw=(p/"bundle"/"wm01-integrated-original").read_bytes();need(sha(raw)==load(p/"build.json")["bundle_sha256"] and packet["run_id"]==a.run_id)
        env=UnityPy.load(raw);owner=[x for x in env.objects if x.type.name=="AssetBundle"];need(len(owner)==1)
        assets=serialized_container(owner[0],owner[0].read_typetree(),{"wm01_integrated_shader":"Shader","wm01_integrated_material":"Material"},{})
        ref=catalog(assets["wm01_integrated_shader"].read_typetree(),packet,a.decoder)
        need(bshader is not None and len(ref)==524 and all(x is not None for x in ref.values()))
        actual=catalog(bshader,packet,a.decoder)
        common=set(ref)&set(actual);o.update(candidate_source_keys_expected=524,candidate_scene_keys=len(actual),candidate_scene_keys_missing=len(set(ref)-set(actual)),candidate_scene_keys_extra=len(set(actual)-set(ref)),candidate_scene_decoded_pairs=sum(x is not None for x in actual.values()),candidate_scene_pair_hashes_exact=sum(ref[k]==actual[k] for k in common))
        need(all(z["binary_slot_gate"] for z in o["arms"]) and all(o[k] for k in ("rollback_binary_graph_exact","mesh_geometry_fields_exact_across_arms","texture_payloads_exact_across_arms","numeric_materials_exact_across_arms","hierarchy_exact_across_arms","slot0_shader_class_exact_across_arms")) and o["candidate_scene_keys_missing"]==o["candidate_scene_keys_extra"]==0 and o["candidate_scene_pair_hashes_exact"]==524)
        o.update(status="OBSERVED_TRACED_ANDROID_SCENE_BUNDLES_ABA",phase="complete",android_scene_bundle_binary_verified=True,android_runtime_draw_verified=False)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SCENE_BUNDLE_VERIFY "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_TRACED_ANDROID_SCENE_BUNDLES_ABA" else 2
class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_pointer(self):
        from types import SimpleNamespace as S
        b=S(name="b",externals=[],objects={});t=S(type=S(name="Mesh"),path_id=-1,assets_file=b);b.objects[-1]=t
        a=S(name="a",externals=[S(path="archive:/x/b")],objects={});o=S(type=S(name="MeshFilter"),path_id=1,assets_file=a);a.objects[1]=o
        r=Resolver([o,t]);self.assertIs(r.ptr(o,dict(m_FileID=1,m_PathID=-1),"Mesh"),t)
        with self.assertRaises(ValueError):r.ptr(o,dict(m_FileID=1,m_PathID=-1),"Texture2D")
    def test_stage(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"Assets/Editor").mkdir(parents=True);stage_editor(p)
            s=(p/"Assets/Editor/Wm01SceneImportProbe.cs").read_text()
            self.assertEqual(s.count("Wm01SceneBundleProbe.Build("),1);self.assertIn("Wm01SceneBundleProbe.Finish(root);",s)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage-editor","verify"));p.add_argument("--project",type=Path);p.add_argument("--import-receipt",type=Path);p.add_argument("--decoder",type=Path);p.add_argument("--run-id");p.add_argument("--out",type=Path);a=p.parse_args()
    if a.mode=="stage-editor":stage_editor(a.project);return 0
    return verify(a)
if __name__=="__main__":raise SystemExit(main())
