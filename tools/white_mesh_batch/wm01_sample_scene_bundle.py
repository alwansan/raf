"""Build/verify actual Android streamed scene bundles of the traced export subset.
No original asset bytes, private shader keys or source IDs are published.
A built bundle is not an Android execution or full original scene proof.
"""
import argparse,collections,json,subprocess,unittest
from pathlib import Path,PurePosixPath
from tools.white_mesh_batch import wm01_scene_import_stage as stage
from tools.white_mesh_batch import wm01_restored_shader_sample_import as sample
from tools.white_mesh_batch import wm01_scene_bundle_probe as base_bundle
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
    sample.history()
    a=load(Path("clients/WHITE_MESH/actual-47544333452.json"));q=a["observation"];s=a["stage"];v=a["shader_verify"]
    need(a["run_id"]==47544333452 and a["job_id"]==145749437998 and a["head_sha"]=="c710e3fb3b9a66d46b42c06ddc4b332a1902d768" and a["conclusion"]=="success")
    need(q["status"]=="OBSERVED_FOUR_TRACED_SAMPLE_EDITOR_IMPORT_ABA" and q["verified_cases"]==4 and q["actual_editor_arms"]==12 and q["actual_editor_child_exit"]==0 and q["rollback_bytes_exact"] is True and q["private_payload_unchanged"] is True)
    need(s["status"]=="PREPARED_FOUR_TRACED_SAMPLE_SCENES" and s["batch_payload_files"]==52 and s["batch_texture_targets"]==13 and [x["scene_documents"] for x in s["batch_retained_scene_counts"]]==[16,20,22,22])
    need(v["decoded_pairs"]==v["source_named_graph_exact_pairs"]==v["source_compatible_pairs"]==524 and v["source_exact_io_pairs"]==484 and v["compiler_errors"]==0 and v["properties_exact"] is True)

def stage_editor(project):
    history()
    path=Path("tools/white_mesh_batch/Wm01SampleSceneImport.cs")
    raw=path.read_bytes()
    import hashlib
    need(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()=="593259fbef2f09986e955719f4571f49d0a89996")
    s=raw.decode()
    def replace(old,new):
        nonlocal s
        need(s.count(old)==1);s=s.replace(old,new)
    replace("     for(int k=0;k<4;k++){","     Wm01SampleSceneBundle.Begin(batch.run_id,root);\n     for(int k=0;k<4;k++){")
    replace("         Need(Admit(arm,q));","         Need(Admit(arm,q));Wm01SampleSceneBundle.Build(q,project,root,name,b,()=>Tracked(q,project,b));")
    replace("     Need(arms.Count==12);r.complete=true;","     Need(arms.Count==12);Wm01SampleSceneBundle.Finish(root);r.complete=true;")
    d=project/"Assets/Editor";need(d.is_dir());(d/"Wm01SampleSceneImport.cs").write_text(s)
    for n in ("Wm01SampleSceneBundle.cs","Wm01IntegratedOriginalBuild.cs"):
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
    need(layer==q["layer"] and len(chain)==len(expected) and 1<=len(chain)<=256)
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
    chain,same=hierarchy_check(r,mr,mt,q);report.update(hierarchy_depth=len(chain),exported_chain_vectors_exact=same)
    mesh=r.ptr(mf,ft["m_Mesh"],"Mesh");g=mesh_geometry(mesh)
    need(g["vertex_count"]==q["vertex_count"] and [x["indexCount"] for x in mesh.read_typetree()["m_SubMeshes"]]==[q["index_count"]])
    report["geometry_counts_exact"]=True
    from tools.gt_distinct_rank_candidate import audit as candidate
    mats=[r.ptr(mr,p,"Material") for p in mt["m_Materials"]];need(len(mats)==1 and len(set(map(objkey,mats)))==1)
    report["ordered_material_rows"]=1
    target_by_source={};source_by_target={};textures={};numeric=[];shader_keys=[];shader_object=None;material_stats=[]
    report["material_rows"]=material_stats
    for i,(o,row) in enumerate(zip(mats,q["materials"],strict=True)):
        t=o.read_typetree();s=r.ptr(o,t["m_Shader"],"Shader",engine=True)
        z=dict(ordinal=i,shader_class="unproved",shader_identity_exact=False,keywords_exact=False,numeric_exact=False,uv_exact=0,null_exact=0,nonnull_exact=0)
        material_stats.append(z)
        if isinstance(s,tuple):
            z["shader_class"]="engine_external";z["shader_identity_exact"]=ordinal!=1 and s[2]==row["shader_a_file_id"]
            shader_keys.append(s)
        elif s is not None:
            n=shader_name(s);z["shader_class"]="packaged_shader";z["shader_identity_exact"]=n==build["shader_names"][i]
            shader_keys.append((z["shader_class"],n))
            if ordinal==1:
                need(n=="Hidden/WM01/IntegratedOriginalRoutes" and (shader_object is None or objkey(shader_object)==objkey(s)));shader_object=s
        else:shader_keys.append(None)
        z["keywords_exact"]=sorted(graph.keywords(t))==row["keywords"]
        before=tx.material_doc((ROOT/f"case{q['case_index']}-a{i}.mat").read_bytes(),row["file_id"])
        # Typed scalar values are parsed independently from the saved material YAML.
        from scripts.gt_particle108_local_texture_document import strict_mapping
        raw=(ROOT/f"case{q['case_index']}-a{i}.mat").read_text(encoding="utf-8-sig")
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
    need(set(textures)=={(x["guid"],x["file_id"]) for x in q["textures"]} and len(target_by_source)==len(source_by_target)==len(q["textures"]) and all(z["slot_population_exact"] for z in material_stats))
    report["binary_slot_gate"]=report["uv_exact"]==len(q["materials"][0]["slots"]) and report["null_exact"]==sum(x["file_id"]==0 for x in q["materials"][0]["slots"]) and report["nonnull_exact"]==sum(x["file_id"]!=0 for x in q["materials"][0]["slots"]) and report["shader_identity_rows"]==report["saved_keywords_rows"]==report["numeric_rows"]==1
    return dict(mesh=g,chain=chain,textures=textures,numeric=numeric,shader_keys=shader_keys),None if shader_object is None else shader_object.read_typetree()
def verify(a):
    o=dict(status="INCONCLUSIVE",phase="history",game_runtime=False,physical_phone=False,original_payload_exported=False,full_original_scene_import_verified=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        history()
        s=load(a.import_receipt);need(s["status"]=="OBSERVED_FOUR_TRACED_SAMPLE_EDITOR_IMPORT_ABA" and s["verified_cases"]==4 and s["actual_editor_arms"]==12 and s["rollback_bytes_exact"] is True and s["private_payload_unchanged"] is True)
        packet=load(ROOT/"input.json");b=load(ROOT/"scene-bundle-build.json")
        cases=packet["cases"]
        o["editor_scene_bundles_built"]=sum(x.get("built") is True for x in b.get("arms",[])[:12])
        need(packet["run_id"]==b["run_id"]==a.run_id and b["input_sha256"]==sha((ROOT/"input.json").read_bytes()) and b["complete"] is True and len(cases)==4 and len(b["arms"])==12)
        need(all(x["built"] and x["manifest_no_external_bundles"] and x["tracked_before"] and x["tracked_after"] and x["compiler_errors"]==x["unexpected_dependencies"]==0 for x in b["arms"]))
        import UnityPy
        p=ir.P;shader_packet=load(p/"input.json");raw=(p/"bundle"/"wm01-integrated-original").read_bytes()
        need(sha(raw)==load(p/"build.json")["bundle_sha256"] and shader_packet["run_id"]==a.run_id)
        env=UnityPy.load(raw);owner=[x for x in env.objects if x.type.name=="AssetBundle"];need(len(owner)==1)
        assets=serialized_container(owner[0],owner[0].read_typetree(),{"wm01_integrated_shader":"Shader","wm01_integrated_material":"Material"},{})
        ref=base_bundle.catalog(assets["wm01_integrated_shader"].read_typetree(),shader_packet,a.decoder)
        need(len(ref)==524 and all(x is not None for x in ref.values()))
        o["cases"]=[];all_exact=True
        for i,q in enumerate(cases):
            need(q["case_index"]==i and len(q["materials"])==1 and len(q["chain"]) in (7,9,10))
            o["phase"]="binary_sample_"+str(i);case={"case_index":i,"arms":[]};o["cases"].append(case);measured=[];bshader=None
            rows=b["arms"][3*i:3*i+3]
            need([x["name"] for x in rows]==list(NAMES) and all(x["case_index"]==i for x in rows) and len({x["scene_sha256"] for x in rows})==1)
            for j,n in enumerate(NAMES):
                row={"name":n};case["arms"].append(row)
                z,sh=read_arm(ROOT/"scene-bundles"/("case"+str(i))/n/"wm01-traced-scene",q,rows[j],j,row)
                measured.append(z)
                if j==1:need(sh is not None);bshader=sh
                else:need(sh is None)
            case.update(rollback_binary_graph_exact=measured[0]==measured[2],mesh_geometry_fields_exact_across_arms=measured[0]["mesh"]==measured[1]["mesh"]==measured[2]["mesh"],texture_payloads_exact_across_arms=measured[0]["textures"]==measured[1]["textures"]==measured[2]["textures"],numeric_materials_exact_across_arms=measured[0]["numeric"]==measured[1]["numeric"]==measured[2]["numeric"],hierarchy_exact_across_arms=measured[0]["chain"]==measured[1]["chain"]==measured[2]["chain"])
            actual=base_bundle.catalog(bshader,shader_packet,a.decoder)
            common=set(ref)&set(actual)
            case.update(candidate_scene_keys=len(actual),candidate_scene_keys_missing=len(set(ref)-set(actual)),candidate_scene_keys_extra=len(set(actual)-set(ref)),candidate_scene_decoded_pairs=sum(x is not None for x in actual.values()),candidate_scene_pair_hashes_exact=sum(ref[k]==actual[k] for k in common))
            case["admitted"]=all(z["binary_slot_gate"] for z in case["arms"]) and all(case[k] for k in ("rollback_binary_graph_exact","mesh_geometry_fields_exact_across_arms","texture_payloads_exact_across_arms","numeric_materials_exact_across_arms","hierarchy_exact_across_arms")) and case["candidate_scene_keys_missing"]==case["candidate_scene_keys_extra"]==0 and case["candidate_scene_pair_hashes_exact"]==524
            all_exact=all_exact and case["admitted"]
        o["verified_binary_cases"]=sum(c["admitted"] for c in o["cases"])
        o["total_exact_candidate_pairs_across_cases"]=sum(c["candidate_scene_pair_hashes_exact"] for c in o["cases"])
        need(all_exact and o["verified_binary_cases"]==4)
        o.update(status="OBSERVED_FOUR_TRACED_ANDROID_SCENE_BUNDLES_ABA",phase="complete",android_scene_bundle_binary_verified=True,android_runtime_draw_verified=False)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_SAMPLE_BUNDLE_VERIFY "+json.dumps(o,sort_keys=True))
    return 0 if o["status"]=="OBSERVED_FOUR_TRACED_ANDROID_SCENE_BUNDLES_ABA" else 2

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
            s=(p/"Assets/Editor/Wm01SampleSceneImport.cs").read_text()
            self.assertEqual(s.count("Wm01SampleSceneBundle.Build("),1);self.assertIn("Wm01SampleSceneBundle.Finish(root);",s)
def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage-editor","verify"));p.add_argument("--project",type=Path);p.add_argument("--import-receipt",type=Path);p.add_argument("--decoder",type=Path);p.add_argument("--run-id");p.add_argument("--out",type=Path);a=p.parse_args()
    if a.mode=="stage-editor":stage_editor(a.project);return 0
    return verify(a)
if __name__=="__main__":raise SystemExit(main())
