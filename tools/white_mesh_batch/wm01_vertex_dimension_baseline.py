"""Source-bound baseline-only WM01 dimension byte diagnostic.
No candidate shader compilation, mesh edits, geometry admission or Android draw.
Raw tables, raw buffers, asset identity and Unity MeshData reports remain private.
"""
import argparse,json,unittest
from pathlib import Path
from types import SimpleNamespace
from tools.white_mesh_batch import wm01_new_material_shader_transaction as transaction
from tools.white_mesh_batch import wm01_preserved_consumer_scene_import as baseline
from tools.white_mesh_batch import wm01_sample_scene_bundle as binary
from tools.white_mesh_batch import wm01_vertex_layout_contract as layout
from tools.white_mesh_batch import wm01_vertex_layout_observation as observer
from scripts import gt_verify_original_mesh_export as geo
from scripts.compare_exported_mesh_geometry import load_mesh_yaml

tx=transaction.tx;ROOT=transaction.ROOT;need=transaction.need;load=transaction.load;sha=transaction.sha

def history():
    transaction.history()
    p=load(Path("clients/WHITE_MESH/actual-48154557066.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"])==(48154557066,147790302496,"bff7244d797f0b0748328eba07ce3caf22dcd94c","failure",73))
    need(q["diagnostically_read_scene_bundles"]==9 and q["independently_exact_aba_cases"]==0)
    need(q["all_material_control_bundles_invariant"] and all(x["binary_mesh_identical_across_arms"] and x["diagnostic_shader_only_invariance"] for x in q["case_checks"]))
    need(len(q["scene_checks"])==9 and all(x["channel_descriptor_gap"]["changed_fields"]==dict(dimension=1,format=0,offset=0,stream=0) and x["other_binary_checks_complete"] for x in q["scene_checks"]))
    p=load(Path("clients/WHITE_MESH/actual-48158574398.json"))
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"])==(48158574398,147804580681,"53982a12ee995ce543c66abe09fbe0a8b3b86137","success",13))
    need(p["source_free"] is True and p["actual_unity_compile"] is False)
    p=load(Path("clients/WHITE_MESH/actual-48160414854.json"));q=p["observation"]
    need((p["run_id"],p["job_id"],p["head_sha"],p["conclusion"],p["authored_controls"])==(48160414854,147811086449,"d507e67368f9c00461bf9454aa1790e39e78feaf","failure",87))
    need(p["stage"]["source_rehash_gate_passed"] and p["stage"]["source_bound_scenes"]==3 and q["editor_status"]=="INCONCLUSIVE" and q["editor_phase"]=="material_control")

def stage(a,o):
    from tools.white_mesh_batch import wm01_exact_source_shader_consumers as census
    history();old=tx.identity_plan;captured={}
    def hook(cfg,src,chosen):
        b=old(cfg,src,chosen)
        def inspect(*args):return transaction.packet_capture(cfg,src,chosen,*args,{},capture_only=True)
        captured.update(census.observe(src,chosen,o,inspect));o["phase"]="source_rehash";return b
    try:
        need(not ROOT.exists() and not transaction.P.exists());tx.identity_plan=hook
        rc=tx.source(SimpleNamespace(manifest=a.manifest,tool=a.tool,out=a.out.with_name("scope.json"),run_id=a.run_id))
        need(rc==0 and captured["inventory_unchanged"] and captured["new_transaction_capture_only"] and captured["new_transaction_source_shader_bound"])
        need((captured["new_transaction_sample_index"],captured["new_transaction_scenes"],captured["new_transaction_textures"],captured["new_transaction_files"])==(3,3,3,20))
        need(not transaction.P.exists() and not (ROOT/"candidate-binding-private.json").exists())
        p=load(ROOT/"input.json");need(p["run_id"]==a.run_id and len(p["files"])==20 and len(p["scenes"])==len(p["textures"])==3 and "candidate" not in p)
        o.update(status="PREPARED_WM01_VERTEX_DIMENSION_BASELINE",phase="complete",source_rehash_gate_passed=True,source_export_geometry_exact=True,source_bound_scenes=3,textures=3,private_files=20,inventory_unchanged=True)
    finally:tx.identity_plan=old

def editor_source(text):
    # Exact single substitutions, only in this disposable baseline wrapper.
    for a,b in (
        ("p.textures.Length==4&&p.scenes.Length==3&&p.files.Length==22&&p.files.Select(x=>x.path).Distinct().Count()==22","p.textures.Length==3&&p.scenes.Length==3&&p.files.Length==20&&p.files.Select(x=>x.path).Distinct().Count()==20"),
        ("assets.Length==5&&assets.Select(x=>x.address).Distinct().Count()==5","assets.Length==1+p.textures.Length&&assets.Select(x=>x.address).Distinct().Count()==assets.Length"),
        ('public string phase="entry";public bool scene_loaded','public Wm01VertexLayoutReadOnly.Observation vertex_layout;public string vertex_layout_failure;public string phase="entry";public bool scene_loaded'),
        ("Need(z.geometry_counts_exact);","Need(z.geometry_counts_exact);try{z.vertex_layout=Wm01VertexLayoutReadOnly.Read(mesh);}catch(Exception e){z.vertex_layout_failure=e.GetType().Name;}"),
        ("public bool private_guard,vulkan_only,tracked_exact;","public bool private_guard,vulkan_only,tracked_exact;public string control_phase=\"entry\",control_failure_category;public int texture_identities_exact,material_control_slots_exact;public bool material_control_identity_exact,material_control_shader_exact,material_control_keywords_exact,material_control_pointer_exact,material_control_complete;"),
        ("public string vertex_layout_failure;","public string vertex_layout_failure,scene_failure_category;"),
        ("z.phase=\"material\";var mats=mr.sharedMaterials;Need(mats.Length==1);z.material_exact=MaterialExact(mats[0],p.material);Need(z.material_exact);","z.phase=\"material\";var mats=mr.sharedMaterials;z.material_exact=mats.Length==1&&MaterialExact(mats[0],p.material);"),
        ("z.slots_exact=Slots(mats[0],p.material.slots);Need(z.slots_exact==9);","z.slots_exact=mats.Length==1&&mats[0]!=null?Slots(mats[0],p.material.slots):0;"),
        ("r.phase=\"material_control\";foreach(var x in p.textures)Need(Identity(AssetDatabase.LoadAssetAtPath<Texture2D>(x.path),x.guid,x.file_id));","r.phase=\"material_reimport\";AssetDatabase.ImportAsset(p.material.path,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);Need(Tracked(p,project));\n     r.phase=\"scene_imports\";foreach(var q in p.scenes){int n=r.scenes.Count;try{Observe(p,q,root,project,r);}catch(Exception e){Need(r.scenes.Count==n+1);r.scenes[n].scene_failure_category=e.GetType().Name;}}\n     r.phase=\"material_control\";try{r.control_phase=\"texture_identity\";foreach(var x in p.textures)if(Identity(AssetDatabase.LoadAssetAtPath<Texture2D>(x.path),x.guid,x.file_id))r.texture_identities_exact++;Need(r.texture_identities_exact==p.textures.Length);"),
        ("var m=AssetDatabase.LoadAssetAtPath<Material>(p.material.path);Need(MaterialExact(m,p.material)&&Slots(m,p.material.slots)==9);r.shader_name=m.shader.name;","r.control_phase=\"material_identity\";var m=AssetDatabase.LoadAssetAtPath<Material>(p.material.path);r.material_control_identity_exact=m!=null&&Identity(m,p.material.guid,p.material.file_id);Need(r.material_control_identity_exact);r.control_phase=\"shader_identity\";r.material_control_shader_exact=m.shader!=null&&Identity(m.shader,p.material.shader_guid,p.material.shader_file_id);Need(r.material_control_shader_exact);r.shader_name=m.shader.name;var so=new SerializedObject(m);var ptr=so.FindProperty(\"m_Shader\");r.control_phase=\"shader_pointer\";r.material_control_pointer_exact=ptr!=null&&ptr.objectReferenceValue==m.shader;Need(r.material_control_pointer_exact);var kws=Keywords(so);r.control_phase=\"keywords\";r.material_control_keywords_exact=kws!=null&&kws.SequenceEqual(p.material.keywords);Need(r.material_control_keywords_exact);r.control_phase=\"slots\";r.material_control_slots_exact=Slots(m,p.material.slots);Need(r.material_control_slots_exact==9);r.control_phase=\"asset_addresses\";"),
        ("r.control=new BundleRow();string name=\"wm01-fifth-control\";Bundle(","r.control_phase=\"bundle\";r.control=new BundleRow();string name=\"wm01-fifth-control\";Bundle("),
        ("r.phase=\"scene_imports\";foreach(var q in p.scenes)Observe(p,q,root,project,r);","r.material_control_complete=true;r.control_phase=\"complete\";}catch(Exception e){r.control_failure_category=e.GetType().Name;}"),
    ):
        need(text.count(a)==1);text=text.replace(a,b)
    return text

def dimension_pair(a,b):
    # Inspect raw serialized bytes before forming a separately labelled hypothesis.
    need(type(a) is tuple and type(b) is tuple and len(a)==len(b)==14)
    need(all(type(r) is tuple and len(r)==4 and all(type(v) is int and 0<=v<=255 for v in r) for rows in (a,b) for r in rows))
    changes=[i for i,(x,y) in enumerate(zip(a,b,strict=True)) if x!=y]
    need(len(changes)<=1)
    if not changes:return dict(classification="RAW_TABLE_EXACT",changed_rows=0,low_nibble_changes=0,upper_nibble_changes=0),a,b
    i=changes[0];x,y=a[i],b[i];need(x[:3]==y[:3])
    lo1,lo2=x[3]&15,y[3]&15;hi1,hi2=x[3]>>4,y[3]>>4
    q=dict(classification="UPPER_NIBBLE_ONLY" if lo1==lo2 else "LOW_NIBBLE_DIFFERENCE",changed_rows=1,semantic_ordinal=i,source_dimension_byte=x[3],bundle_dimension_byte=y[3],source_low_nibble=lo1,bundle_low_nibble=lo2,source_upper_nibble=hi1,bundle_upper_nibble=hi2,low_nibble_changes=int(lo1!=lo2),upper_nibble_changes=int(hi1!=hi2))
    # The hypothetical component dimensions affect only the changed row,
    # and only in the diagnostic layout oracle. No normalization of assets
    # or of geo.compare_geometry, even if the hypothesis is corroborated.
    aa=a[:i]+(x[:3]+(lo1,),)+a[i+1:];bb=b[:i]+(y[:3]+(lo2,),)+b[i+1:]
    return q,aa,bb

def vertex_buffers(path,fid,mesh,expected,actual):
    t=load_mesh_yaml(geo.full_mesh_document_body(path.read_text(encoding="utf-8-sig"),fid),document_body=True)
    raw=geo.hex_payload(t["m_VertexData"]["_typelessdata"]);geo.require_inline_export_storage(t,raw)
    tt=mesh.read_typetree();v=tt["m_VertexData"];other=geo.source_byte_array(v["m_DataSize"]);d=tt["m_StreamData"]
    if d["size"]:
        from UnityPy.helpers.ResourceReader import get_resource_data
        size=d["size"];need(type(size) is int and 0<size<=layout.MAX_BYTES and type(d["offset"]) is int and d["offset"]>=0)
        z=bytes(get_resource_data(d["path"],mesh.assets_file,d["offset"],size));need(len(z)==size and (not other or other==z));other=z
    need(0<len(raw)==len(other)<=layout.MAX_BYTES and raw==other)
    need(geo.digest(raw)==expected["vertex_buffer"]==actual["vertex_buffer"]==geo.digest(other))
    return raw,other

def layout_probe(count,a,b,raw,other,report):
    q,aa,bb=dimension_pair(a,b)
    q.update(raw_buffer_exact=raw==other,source_projection_supported=False,bundle_projection_supported=False,projected_layouts_equal=False,editor_report_present=type(report) is dict,editor_layout_matches_source_projection=False,editor_layout_matches_bundle_projection=False,actual_android_observation_authenticated=False,original_geometry_admitted=False)
    need(raw==other)
    projections=[]
    for key,rows,data in (("source",aa,raw),("bundle",bb,other)):
        try:
            p=layout.projection(count,rows,data);q[key+"_projection_supported"]=True
        except ValueError:p=None
        projections.append(p)
        if p is not None and type(report) is dict and report.get("acquisition")=="editor_mesh_utility":
            try:q["editor_layout_matches_"+key+"_projection"]=observer.compare_private_report(p,report)["reported_mesh_layout_exact"]
            except ValueError:pass
    q["projected_layouts_equal"]=projections[0] is not None and projections[0]==projections[1]
    q["editor_corroborates_both"]=q["projected_layouts_equal"] and q["editor_layout_matches_source_projection"] and q["editor_layout_matches_bundle_projection"]
    return q

def verify(a,o):
    history();s=load(a.stage)
    need(s["status"]=="PREPARED_WM01_VERTEX_DIMENSION_BASELINE" and s["source_rehash_gate_passed"] and s["source_export_geometry_exact"])
    p=load(ROOT/"input.json");r=load(ROOT/"receipt.json")
    o.update(editor_status=r["status"],editor_phase=r["phase"],editor_failure_category=r.get("failure_category"),editor_control_phase=r.get("control_phase"),editor_control_failure_category=r.get("control_failure_category"),editor_control_checks={k:r.get(k) for k in ("texture_identities_exact","material_control_slots_exact","material_control_identity_exact","material_control_shader_exact","material_control_keywords_exact","material_control_pointer_exact","material_control_complete")})
    need(p["run_id"]==r["run_id"]==a.run_id and r["input_sha256"]==sha((ROOT/"input.json").read_bytes()) and r["unity_version"]=="2021.3.45f2" and r["vulkan_only"] and r["private_guard"] and r["tracked_exact"] and r["status"]=="OBSERVED" and r["phase"]=="complete" and int((ROOT/"editor-exit-code").read_text())==0)
    need(len(p["files"])==20 and len(p["textures"])==len(p["scenes"])==len(r["scenes"])==3 and not transaction.P.exists())
    for f in p["files"]:need(sha((ROOT/"payload"/f["path"]).read_bytes())==f["sha256"])
    o["phase"]="material_control";o["control_verified"]=False;sig=sk=None
    try:
        need(r["material_control_complete"])
        objects,res=baseline.open_bundle(ROOT/"control"/"wm01-fifth-control",r["control"])
        owners=[x for x in objects if x.type.name=="AssetBundle"];need(len(owners)==1)
        want={x["address"]:(x,"Texture2D") for x in p["textures"]};want[p["material"]["address"]]=(p["material"],"Material");targets={}
        for e in owners[0].read_typetree()["m_Container"]:
            k,v=e if isinstance(e,(list,tuple)) else (e["first"],e["second"]);need(k in want and k not in targets)
            targets[k]=res.ptr(owners[0],v["asset"],want[k][1])
        need(set(targets)==set(want) and len(set(map(binary.objkey,targets.values())))==4)
        sig,sk,seen=baseline.material_check(res,targets[p["material"]["address"]],p,shader_name=r["shader_name"],expected_texture_count=3)
        for x in p["textures"]:need(seen[binary.objkey(targets[x["address"]])]==x["guid"] and sig[x["guid"]]==binary.texture_sig(targets[x["address"]]))
        o["control_verified"]=True
    except Exception as e:o["control_failure_type"]=type(e).__name__
    o["cases"]=[]
    for i,(q,z) in enumerate(zip(p["scenes"],r["scenes"],strict=True)):
        row=dict(case_index=i,complete=False,geometry_diagnostic_complete=False,editor_source_projection_match=False,editor_bundle_built=z.get("built") is True,editor_scene_phase=z.get("phase"),editor_scene_failure=z.get("scene_failure_category"),editor_material_exact=z.get("material_exact") is True,editor_slots_exact=z.get("slots_exact"));o["cases"].append(row)
        try:
            row["phase"]="editor_binding";need(q["case_index"]==z["case_index"]==i and z["world_exact"] and z["local_vectors_numeric_exact"]==len(q["chain"])*3)
            need(all(z[k] is True for k in ("scene_loaded","anchors_exact","mesh_exact","geometry_counts_exact","active_layer_exact")))
            path=ROOT/"payload"/q["mesh"]["path"];fid=q["mesh"]["file_id"];expected=geo.export_geometry(path,fid)
            row["editor_mesh_binding_verified"]=True
            row["editor_observer_failed"]=bool(z.get("vertex_layout_failure"))
            row["phase"]="editor_source_layout"
            tree=load_mesh_yaml(geo.full_mesh_document_body(path.read_text(encoding="utf-8-sig"),fid),document_body=True)
            raw=geo.hex_payload(tree["m_VertexData"]["_typelessdata"]);geo.require_inline_export_storage(tree,raw)
            need(geo.digest(raw)==expected["vertex_buffer"])
            dims=expected["vertex_channels"]
            projected=tuple(x[:3]+(x[3]&15,) for x in dims)
            row["source_upper_nibble_rows"]=sum(x[3]>>4!=0 for x in dims)
            row["source_projection_supported"]=False
            try:
                pp=layout.projection(expected["vertex_count"],projected,raw);row["source_projection_supported"]=True
                if type(z.get("vertex_layout")) is dict and z["vertex_layout"].get("acquisition")=="editor_mesh_utility":
                    row["editor_source_projection_match"]=observer.compare_private_report(pp,z["vertex_layout"])["reported_mesh_layout_exact"]
            except ValueError:pass
            need(z["built"] and z["unexpected_dependencies"]==0)
            row["phase"]="binary_scene_binding";objects,res=baseline.open_bundle(ROOT/"scenes"/f"case{i}"/"wm01-fifth-scene",z)
            containers=[e[0] if isinstance(e,(list,tuple)) else e.get("first",e.get("m_First")) for x in objects if x.type.name=="AssetBundle" for e in x.read_typetree().get("m_Container",[])]
            need(any(isinstance(x,str) and x.casefold()==q["scene"].casefold() for x in containers))
            rr=[x for x in objects if x.type.name=="MeshRenderer"];ff=[x for x in objects if x.type.name=="MeshFilter"];need(len(rr)==len(ff)==1)
            mr,mf=rr[0],ff[0];rd,fd=mr.read_typetree(),mf.read_typetree()
            need(rd["m_Enabled"] in (True,1) and binary.objkey(res.ptr(mr,rd["m_GameObject"],"GameObject"))==binary.objkey(res.ptr(mf,fd["m_GameObject"],"GameObject")))
            _,n=binary.hierarchy_check(res,mr,rd,q);need(n==len(q["chain"])*3)
            row["phase"]="geometry";mesh=res.ptr(mf,fd["m_Mesh"],"Mesh");path=ROOT/"payload"/q["mesh"]["path"];fid=q["mesh"]["file_id"]
            actual=binary.mesh_geometry(mesh);expected=geo.export_geometry(path,fid);diff,zeros=geo.compare_geometry(expected,actual)
            row.update(original_geometry_fields_exact=10-len(diff),geometry_differing_fields=sorted(diff),bind_pose_signed_zero_components=zeros)
            need(len(expected)==len(actual)==10 and (not diff or diff==["vertex_channels"]))
            raw,other=vertex_buffers(path,fid,mesh,expected,actual)
            row.update(layout_probe(expected["vertex_count"],expected["vertex_channels"],actual["vertex_channels"],raw,other,z.get("vertex_layout")))
            row["editor_observer_failed"]=bool(z.get("vertex_layout_failure"))
            row["geometry_diagnostic_complete"]=True
            row["phase"]="material";need(o["control_verified"] and z["material_exact"] and z["slots_exact"]==9 and len(rd["m_Materials"])==1)
            m=res.ptr(mr,rd["m_Materials"][0],"Material");t,k,_=baseline.material_check(res,m,p,control=sig,shader_name=r["shader_name"],expected_texture_count=3)
            need(t==sig and k==sk);row.update(phase="complete",complete=True,material_slots_exact=9,texture_signatures_exact=3,local_vectors_exact=n)
        except Exception as e:row.update(failure_type=type(e).__name__)
    need(all(sha((ROOT/"payload"/f["path"]).read_bytes())==f["sha256"] for f in p["files"]))
    o.update(private_payload_unchanged=True,source_rehash_gate_passed=True,binary_cases_complete=sum(x["complete"] for x in o["cases"]),geometry_diagnostics_complete=sum(x["geometry_diagnostic_complete"] for x in o["cases"]),editor_source_layout_matches=sum(x["editor_source_projection_match"] for x in o["cases"]),editor_reports_corroborating_both=sum(x.get("editor_corroborates_both") is True for x in o["cases"]),phase="complete")
    if o["binary_cases_complete"]==3:o["status"]="OBSERVED_WM01_VERTEX_DIMENSION_BASELINE"
    elif o["geometry_diagnostics_complete"]==3:o["status"]="OBSERVED_WM01_DIMENSION_ONLY_MATERIAL_CONTROL_UNPROVED"

class Controls(unittest.TestCase):
    def fixture(self):
        a=((0,0,0,3),(0,12,0,3),(0,0,0,0),(0,0,0,0),(1,0,0,2))+((0,0,0,0),)*9
        b=a[:4]+((1,0,0,18),)+a[5:]
        return a,b,bytes(range(64))
    def test_history(self):history()
    def test_dimension_upper_and_low_are_not_conflated(self):
        a,b,raw=self.fixture();q,x,y=dimension_pair(b,a)
        self.assertEqual(q["classification"],"UPPER_NIBBLE_ONLY");self.assertEqual(q["semantic_ordinal"],4);self.assertEqual(x,y)
        c=a[:4]+((1,0,0,3),)+a[5:];q,x,y=dimension_pair(a,c)
        self.assertEqual(q["classification"],"LOW_NIBBLE_DIFFERENCE");self.assertNotEqual(x,y)
    def test_exact_and_unexpected_changes(self):
        a,b,raw=self.fixture();self.assertEqual(dimension_pair(a,a)[0]["classification"],"RAW_TABLE_EXACT")
        for bad in (a[:-1],a[:4]+((1,1,0,2),)+a[5:],a[:4]+((1,0,0,True),)+a[5:],b[:1]+((0,12,0,4),)+b[2:]):
            with self.assertRaises(ValueError):dimension_pair(a,bad)
    def test_projection_without_actual_observer_is_not_admission(self):
        a,b,raw=self.fixture();q=layout_probe(2,b,a,raw,raw,None)
        self.assertTrue(q["projected_layouts_equal"]);self.assertFalse(q["editor_corroborates_both"]);self.assertFalse(q["original_geometry_admitted"])
    def test_editor_corroboration_stays_diagnostic(self):
        a,b,raw=self.fixture();p=layout.projection(2,a,raw)
        report=dict(schema="wm01_vertex_layout_readonly_v1",unity_version="2021.3.45f2",acquisition="editor_mesh_utility",readable=False,vertex_count=2,channels=[dict(zip(("semantic","stream","offset","format","dimension"),x)) for x in p["channels"]],streams=[dict(zip(("stream","stride","length","sha256"),x)) for x in p["streams"]])
        q=layout_probe(2,b,a,raw,raw,report);self.assertTrue(q["editor_corroborates_both"]);self.assertFalse(q["original_geometry_admitted"])
        report["streams"][0]["sha256"]="0"*64;self.assertFalse(layout_probe(2,b,a,raw,raw,report)["editor_corroborates_both"])
        with self.assertRaises(ValueError):layout_probe(2,b,a,raw,raw[:-1]+b"\x00",report)
    def test_editor_wrapper_single_exact_insertion(self):
        original=Path("tools/white_mesh_batch/Wm01FifthBaselineScene.cs").read_text();new=editor_source(original)
        self.assertIn("Wm01VertexLayoutReadOnly.Read(mesh)",new);self.assertIn("p.textures.Length==3",new);self.assertIn("p.files.Length==20",new)
        self.assertLess(new.index('r.phase="scene_imports"'),new.index('r.phase="material_control"'))
        self.assertIn("ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate",new)
        self.assertIn("r.material_control_complete=true",new)
        self.assertIn("assets.Select(x=>x.address).Distinct().Count()==assets.Length",new)
        self.assertNotIn("assets.Select(x=>x.address).Distinct().Count()==5",new)
        with self.assertRaises(ValueError):editor_source(new)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("stage","verify"))
    for k in ("manifest","tool","stage","out"):p.add_argument("--"+k,type=Path,required=k=="out")
    p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="entry",run_id=a.run_id,candidate_shader_rebuilt=False,original_geometry_admitted=False,game_runtime=False,physical_phone=False,production_modified=False,original_payload_exported=False,XAPK=False)
    try:stage(a,o) if a.mode=="stage" else verify(a,o)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_VERTEX_DIMENSION_BASELINE_"+a.mode.upper()+" "+json.dumps(o,sort_keys=True))
    return 0 if o["status"].startswith(("PREPARED_","OBSERVED_")) else 2
if __name__=="__main__":raise SystemExit(main())
