"""Authenticated original BC1 + exact nested coordinate, authored witness only.
Never import original Gradient document or original managed code.
"""
import argparse
import hashlib
import json
import re
import unittest
from pathlib import Path
from scripts import gt_gradient_texture_native_roundtrip as old
from scripts import gt_gradient_texture_pointer_matrix_admission as admission
from scripts import gt_gradient_texture_pointer_matrix_pinned_toolchain as toolchain
from scripts import gt_gradient_original_pointer_delta_audit as audit
from scripts import gt_gradient_pointer_type_delta as delta
from scripts import gt_gradient_original_import_boundary as boundary
from scripts import gt_gradient_texture_payload_join as payload
from scripts import gt_gradient_external_pointer_join as join
from scripts.gt_zip2_payloads import fingerprint

need=old.need
GUID="b8f33510b7c344e4b13c088acd450001"
META=old.WITNESS+".meta"
IDENT=re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,127}")
FILES=("projection-type3.asset","projection-type2.asset","projection-query.json")
def namepath(path):
    need(type(path) is tuple and len(path)==2 and all(type(k) is str and IDENT.fullmatch(k) for k in path),"nested_coordinate_shape")
    need(path[0]!="GTTextureReferenceWitness" and path[1]!="GTNestedTextureProjectionRoot","nested_coordinate_name")
    return path

def authored_code(path):
    a,b=namepath(path)
    return ("using System;\nusing UnityEngine;\n"
            "[Serializable] public sealed class GTNestedTextureProjectionRoot { public Texture2D @"+b+"; }\n"
            "public sealed class GTTextureReferenceWitness : ScriptableObject { public GTNestedTextureProjectionRoot @"+a+"; }\n").encode()

def projected(path,ep):
    a,b=namepath(path);g,f,t=ep
    need(t==3 and f==2800000 and boundary.GUID.fullmatch(g) and g!=GUID,"projection_tuple")
    raw=("%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n--- !u!114 &11400000\nMonoBehaviour:\n"
         "  m_ObjectHideFlags: 0\n  m_CorrespondingSourceObject: {fileID: 0}\n  m_PrefabInstance: {fileID: 0}\n"
         "  m_PrefabAsset: {fileID: 0}\n  m_GameObject: {fileID: 0}\n  m_Enabled: 1\n  m_EditorHideFlags: 0\n"
         "  m_Script: {fileID: 11500000, guid: "+GUID+", type: 3}\n  m_Name: GTNestedProjection\n  m_EditorClassIdentifier: \n"
         "  "+a+":\n    "+b+": {fileID: 2800000, guid: "+g+", type: 3}\n").encode()
    out=delta.roundtrip(raw,document_sha=delta.sha(raw),fid=11400000,path=path,expected=ep)
    need(join.exported_pointer(boundary.decode_asset(raw,11400000))==(path,ep),"projection_old_tuple")
    need(join.exported_pointer(boundary.decode_asset(out,11400000))==(path,(g,f,2)),"projection_new_tuple")
    return raw,out

def patch_editor(src):
    need(src.count('            string yaml="%YAML 1.1')==1 and src.count('            r.sourcePinsAfterExact=')==1,"editor_anchor")
    start=src.index('            string yaml="%YAML 1.1');end=src.index('            r.sourcePinsAfterExact=',start)
    body=r'''
            var projection=JsonUtility.FromJson<ProjectionQuery>(File.ReadAllText(Path.Combine(dir,"projection-query.json")));
            Need(projection!=null&&projection.runId==q.runId&&projection.scriptGuid==sg&&projection.path.Length==2);
            var pr=new ProjectionReport{runId=q.runId};
            string coordinate=string.Join(".",projection.path);
            for(int i=0;i<3;i++){
                var row=new ProjectionRow{arm=i,type=i==1?2:3};pr.rows.Add(row);
                byte[] bytes=File.ReadAllBytes(Path.Combine(dir,"projection-type"+row.type+".asset"));
                Need(Sha(bytes)==(row.type==2?projection.type2Sha:projection.type3Sha));
                string file="Assets/GTNestedProjection"+i+".asset";
                WriteNew(file,bytes);
                AssetDatabase.ImportAsset(file,ImportAssetOptions.ForceSynchronousImport|ImportAssetOptions.ForceUpdate);
                var obj=AssetDatabase.LoadAssetAtPath<GTTextureReferenceWitness>(file);
                row.loaded=obj!=null;
                if(obj!=null){
                    using(var so=new SerializedObject(obj)){
                        var field=so.FindProperty(coordinate);
                        row.fieldExact=field!=null&&field.propertyType==SerializedPropertyType.ObjectReference&&field.propertyPath==coordinate;
                        if(row.fieldExact){
                            var tex=field.objectReferenceValue as Texture2D;
                            row.present=tex!=null;
                            if(tex!=null){
                                row.objectExact=tex==loaded;
                                row.rawExact=Raw(tex,q)&&Descriptor(tex,q)&&Sample(tex,q)&&ColorExact(tex,q);
                                string g2;long id2;
                                row.tupleExact=AssetDatabase.TryGetGUIDAndLocalFileIdentifier(tex,out g2,out id2)&&g2==q.guid&&id2==q.localId;
                            }
                        }
                    }
                    Resources.UnloadAsset(obj);
                }
                row.bytesExact=Hash(file)==Sha(bytes);
                row.deleted=AssetDatabase.DeleteAsset(file)&&!File.Exists(file)&&!File.Exists(file+".meta");
                File.WriteAllText(Path.Combine(dir,"projection-result.json"),JsonUtility.ToJson(pr));
                Need(row.loaded&&row.fieldExact&&row.bytesExact&&row.deleted);
                Need(row.present==(i==1)&&row.objectExact==(i==1)&&row.rawExact==(i==1)&&row.tupleExact==(i==1));
            }
            pr.complete=true;
            File.WriteAllText(Path.Combine(dir,"projection-result.json"),JsonUtility.ToJson(pr));
            r.witnessLoaded=pr.rows.All(x=>x.loaded);
            r.witnessReferenceExact=pr.rows[1].objectExact&&pr.rows[1].rawExact&&pr.rows[1].tupleExact;
            r.witnessTupleUnchanged=pr.rows.All(x=>x.bytesExact);
'''
    declarations=r'''
    [Serializable] sealed class ProjectionQuery { public string runId,scriptGuid,type2Sha,type3Sha; public string[] path; }
    [Serializable] sealed class ProjectionRow { public int arm,type;public bool loaded,fieldExact,present,objectExact,rawExact,tupleExact,bytesExact,deleted; }
    [Serializable] sealed class ProjectionReport { public string runId;public bool complete;public System.Collections.Generic.List<ProjectionRow> rows=new System.Collections.Generic.List<ProjectionRow>(); }
'''
    return (src[:start]+body+src[end:]).replace("    public static void Run(){",declarations+"    public static void Run(){",1)

def pins(path):return list(fingerprint(path))
def stage(a):
    p=old.jread(a.projection_prior,1048576);q=p["observed"]
    need(p["run"]==48067463017 and p["conclusion"]=="success" and p["independent_aggregate_pass"] and p["cleanup_pass"] and q["coordinate_exact"] and q["byte_delta_count"]==1 and q["reverse_exact"] and not q["original_pointer_remapped"],"original_candidate_prior")
    toolchain.authenticate_prior(a.toolchain_prior)
    # Reacquire and authenticate exact source texture using already-proven path.
    old.stage(a)
    root,proj=a.native_private,a.stage
    c=old.jread(a.coordinate);q=old.jread(a.query);t=old.jread(root/"texture-query.json")
    path=namepath(tuple(c["path"]))
    ep=(t["guid"],t["localId"],t["pointerType"])
    need(c["generated_texture2d_type_exact"] and GUID not in (q["scriptGuid"],q["assetGuid"],t["guid"]),"projection_identity")
    original=old.read(a.asset,boundary.LIMIT)
    need(delta.sha(original)==q["assetSha"] and join.exported_pointer(boundary.decode_asset(original,q["assetId"]))==(path,ep),"original_coordinate")
    candidate=delta.roundtrip(original,document_sha=q["assetSha"],fid=q["assetId"],path=path,expected=ep)
    need(sum(x!=y for x,y in zip(original,candidate))==1,"original_delta")
    three,two=projected(path,ep)
    old.write(root/FILES[0],three);old.write(root/FILES[1],two)
    old.dump(root/FILES[2],dict(runId=a.run,scriptGuid=GUID,path=list(path),type3Sha=delta.sha(three),type2Sha=delta.sha(two)))
    editor=proj/old.EDITOR;editor.write_text(patch_editor(old.read(editor,1048576).decode()))
    (proj/old.WITNESS).write_bytes(authored_code(path))
    old.write(proj/META,("fileFormatVersion: 2\nguid: "+GUID+"\nMonoImporter:\n  externalObjects: {}\n  serializedVersion: 2\n  defaultReferences: []\n  executionOrder: 0\n  icon: {instanceID: 0}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n").encode())
    (proj/"Packages/manifest.json").write_bytes(toolchain.MANIFEST)
    s=old.jread(root/"stage-state.json")
    s["inputs"]={k:pins(proj/k) for k in (old.EDITOR,old.WITNESS,META,"Packages/manifest.json","ProjectSettings/ProjectVersion.txt")}
    s["private"].update({k:pins(root/k) for k in FILES})
    old.dump(root/"projection-state.json",s)
    need(not any((proj/"Assets").rglob("*.asset")) and not any((proj/"Assets").rglob("*.dll")),"stage_isolation")
    print("GT_NESTED_POINTER_PROJECTION_STAGED")

def verify(a):
    root,proj=a.native_private,a.stage
    p=old.jread(root/"texture-query.json");s=old.jread(root/"projection-state.json")
    need(s["run"]==p["runId"]==a.run,"run")
    need(set(s["inputs"])=={old.EDITOR,old.WITNESS,META,"Packages/manifest.json","ProjectSettings/ProjectVersion.txt"} and set(s["private"])=={"texture-query.json","texture.raw",*FILES},"input_population")
    need(all(pins(root/k)==v for k,v in s["private"].items()),"private_drift")
    need(all(pins(v)==s["original"][k] for k,v in (("asset",a.asset),("meta",a.meta),("query",a.query))),"original_drift")
    need(all(pins(proj/k)==s["inputs"][k] for k in (old.EDITOR,old.WITNESS,"Packages/manifest.json")),"code_config_drift")
    need(admission.version_exact(old.read(proj/"ProjectSettings/ProjectVersion.txt",65536)),"version")
    need(payload.strict_yaml(old.read(proj/META,65536)).get("guid")==GUID,"script_meta")
    need(old.read(proj/"Packages/manifest.json",65536)==toolchain.MANIFEST and toolchain.exact_lock(old.read(proj/"Packages/packages-lock.json",262144)),"toolchain")
    need({x.relative_to(proj).as_posix() for x in (proj/"Assets").rglob("*.cs")}=={old.EDITOR,old.WITNESS} and not any((proj/"Assets").rglob("*.dll")),"script_population")
    need({x.relative_to(proj).as_posix() for x in (proj/"Assets").rglob("*.asset")}=={old.NATIVE},"asset_population")
    need(old.read(root/"editor-output-private",1024).decode().strip()==a.run,"editor_guard")
    r=old.jread(root/"texture-result.json")
    need(set(r)=={"runId","unityVersion","phase","bytes","mips",*old.FLAGS} and r["runId"]==a.run and r["unityVersion"]=="2021.3.45f2" and r["phase"]==0 and r["bytes"]==old.SIZE and r["mips"]==1 and all(r[k] is True for k in old.FLAGS),"editor_result")
    pr=old.jread(root/"projection-result.json")
    need(set(pr)=={"runId","complete","rows"} and pr["runId"]==a.run and pr["complete"] is True and len(pr["rows"])==3,"projection_result")
    for i,x in enumerate(pr["rows"]):
        need(set(x)=={"arm","type","loaded","fieldExact","present","objectExact","rawExact","tupleExact","bytesExact","deleted"} and x["arm"]==i and x["type"]==(2 if i==1 else 3),"row_schema")
        need(all(x[k] is True for k in ("loaded","fieldExact","bytesExact","deleted")) and all(x[k] is (i==1) for k in ("present","objectExact","rawExact","tupleExact")),"row_outcome")
    doc=payload.native_doc(old.read(proj/old.NATIVE,2*old.SIZE+1048576),p["localId"])
    meta=payload.strict_yaml(old.read(proj/(old.NATIVE+".meta"),1048576))
    need(meta.get("guid")==p["guid"] and type(meta.get("NativeFormatImporter")) is dict and meta["NativeFormatImporter"].get("mainObjectFileID")==p["localId"],"native_meta")
    t=dict(m_Width=p["width"],m_Height=p["height"],m_TextureFormat=p["format"],m_MipCount=p["mips"],m_ImageCount=1,m_TextureDimension=2,m_CompleteImageSize=old.SIZE)
    raw=old.read(root/"texture.raw",old.SIZE)
    need(payload.native_compare(t,raw,doc,[old.SIZE])["export_full_mip_chain_exact"],"native_payload")
    t["m_TextureSettings"]={k:p["filter" if v=="filterMode" else v] for k,v,_,_ in payload.SAMPLER};t["m_TextureSettings"]["m_MipBias"]=p["bias"]
    need(payload.sampler(t,doc,native=True)==dict(sampler_fields_exact=6,sampler_fields_differ=0,sampler_fields_unproved=0),"native_sampler")
    pq=old.jread(root/FILES[2]);path=namepath(tuple(pq["path"]));three=old.read(root/FILES[0],1048576);two=old.read(root/FILES[1],1048576)
    need(projected(path,(p["guid"],p["localId"],3))==(three,two),"projection_bytes")
    need(old.read(proj/old.WITNESS,1048576)==authored_code(path),"projection_code")
    return dict(scope="original_native_bc1_exact_nested_coordinate_authored_projection",rows=pr["rows"],one_byte_projection_delta=True,exact_original_coordinate=True,original_inputs_unchanged=True,
                native_saved_payload_exact=True,native_saved_sampler_exact=True,native_meta_exact=True,pinned_toolchain_exact=True,authored_type2_nested_resolved=True,authored_type3_nested_null=True,
                original_gradient_asset_loaded=False,original_pointer_remapped=False,original_managed_code_executed=False,callback_safety_verified=False,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def test_projection(self):
        p=("one","two");a,b=projected(p,("a"*32,2800000,3));self.assertEqual(sum(x!=y for x,y in zip(a,b)),1)
    def test_code(self):self.assertIn(b"Texture2D @class;",authored_code(("root","class")))
    def test_bad_path(self):
        with self.assertRaises(ValueError):authored_code(("a","b\nvoid x(){}"))
    def test_array_path(self):
        with self.assertRaises(ValueError):authored_code(("a",0))
    def test_wrong_type(self):
        with self.assertRaises(ValueError):projected(("a","b"),("a"*32,2800000,2))
    def test_patch(self):
        x=Path("tools/gt_gradient_texture_native/GTGradientTextureNative.cs").read_text();y=patch_editor(x)
        self.assertIn('so.FindProperty(coordinate)',y);self.assertNotIn('string yaml="%YAML',y);self.assertIn('r.sourcePinsAfterExact=',y)

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("zip2","input-root","managed","capture","trace","query","asset","meta","prior","pointer-prior","project","coordinate","texture-prior","stage","native-private","editor","witness","toolchain-prior","projection-prior","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    if a.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_NESTED_POINTER_PROJECTION_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        if a.mode=="stage":stage(a)
        else:
            q=verify(a);old.dump(a.out,q);print("GT_NESTED_POINTER_PROJECTION_CENSUS "+json.dumps(q,sort_keys=True))
    except Exception as e:
        c=str(e);print("GT_NESTED_POINTER_PROJECTION_INCONCLUSIVE="+(c if re.fullmatch(r"[a-z0-9_]{1,80}",c) else "other"));raise SystemExit(2) from None
if __name__=="__main__":main()
