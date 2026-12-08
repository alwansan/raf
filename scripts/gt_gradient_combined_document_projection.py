"""Diagnostic exact original exported YAML clone with authored partial schema.
Only the script GUID is redirected and one native texture PPtr byte changes.
No original managed code, original asset identity, or production modifications.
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

def authored_code(path,q):
    a,b=namepath(path);r=q["root"];fields=q["fields"]
    need(type(r) is str and IDENT.fullmatch(r) and type(fields) is list and len(fields)==3 and len(set(fields))==3 and all(type(x) is str and IDENT.fullmatch(x) for x in fields),"gradient_names")
    forbidden={"GTTextureReferenceWitness","GTNestedTextureProjectionRoot","GTNestedGradientProjectionRoot","m_Script","m_Name"}
    need(not (set((a,b,r,*fields))&forbidden),"reserved_name")
    fs=" ".join("public Gradient[] @"+x+";" for x in fields)
    if a==r:
        need(b not in fields,"field_collision")
        return ("using System;\nusing UnityEngine;\n[Serializable] public sealed class GTNestedTextureProjectionRoot { public Texture2D @"+b+"; "+fs+" }\npublic sealed class GTTextureReferenceWitness : ScriptableObject { public GTNestedTextureProjectionRoot @"+a+"; }\n").encode()
    return ("using System;\nusing UnityEngine;\n[Serializable] public sealed class GTNestedTextureProjectionRoot { public Texture2D @"+b+"; }\n[Serializable] public sealed class GTNestedGradientProjectionRoot { "+fs+" }\npublic sealed class GTTextureReferenceWitness : ScriptableObject { public GTNestedTextureProjectionRoot @"+a+"; public GTNestedGradientProjectionRoot @"+r+"; }\n").encode()

def projected(raw,q,path,ep):
    need(delta.sha(raw)==q["assetSha"] and q["scriptGuid"]!=GUID and ep[0]!=GUID and ep[1:]==(2800000,3),"source_pin")
    doc,node,offset,body=delta.decode(raw,q["assetId"])
    need(doc["m_Script"]=={"fileID":11500000,"guid":q["scriptGuid"],"type":3} and q["scriptId"]==11500000 and q["scriptType"]==3,"original_script")
    n=delta.descend(node,("MonoBehaviour","m_Script","guid"))
    need(n.value==q["scriptGuid"] and n.style is None,"script_scalar")
    lo=offset+len(body[:n.start_mark.index].encode("utf8"));hi=offset+len(body[:n.end_mark.index].encode("utf8"))
    need(hi-lo==32 and raw[lo:hi]==q["scriptGuid"].encode(),"script_span")
    clone=raw[:lo]+GUID.encode()+raw[hi:]
    need(clone[:lo]+q["scriptGuid"].encode()+clone[hi:]==raw,"script_reverse")
    after=boundary.decode_asset(clone,q["assetId"])
    doc["m_Script"]["guid"]=GUID
    need(after==doc,"script_delta")
    two=delta.roundtrip(clone,document_sha=delta.sha(clone),fid=q["assetId"],path=path,expected=ep)
    need(sum(x!=y for x,y in zip(clone,two))==1,"texture_delta")
    for value in (clone,two):
        d=boundary.decode_asset(value,q["assetId"])
        k=boundary.active_keys(d,q)
        need(k["arrays"]==3 and all(v==9 for n,v in k.items() if n!="arrays"),"active_keys")
    return clone,two

def patch_editor(src):
    need(src.count('            string yaml="%YAML 1.1')==1 and src.count('            r.sourcePinsAfterExact=')==1,"editor_anchor")
    start=src.index('            string yaml="%YAML 1.1');end=src.index('            r.sourcePinsAfterExact=',start)
    body=r'''
            var projection=JsonUtility.FromJson<ProjectionQuery>(File.ReadAllText(Path.Combine(dir,"projection-query.json")));
            Need(projection!=null&&projection.runId==q.runId&&projection.scriptGuid==sg&&projection.path.Length==2);
            var pr=new ProjectionReport{runId=q.runId};
            string coordinate=string.Join(".",projection.path);
            var samples=new Color[9,17];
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
                    var rootField=obj.GetType().GetField(projection.root);
                    Need(rootField!=null);
                    var group=rootField.GetValue(obj);Need(group!=null&&projection.fields.Length==3&&projection.entries.Length==9);
                    row.keysExact=true;row.evaluationExact=true;
                    for(int g=0;g<3;g++){
                        var arrayField=group.GetType().GetField(projection.fields[g]);Need(arrayField!=null);
                        var gradients=arrayField.GetValue(group) as Gradient[];Need(gradients!=null&&gradients.Length==3);
                        for(int j=0;j<3;j++){
                            int k=3*g+j;var gradient=gradients[j];Need(gradient!=null);
                            row.keyCount++;
                            row.keysExact&=KeysExact(gradient,projection.entries[k]);
                            for(int u=0;u<17;u++){
                                var value=gradient.Evaluate(u/16f);
                                row.evaluationExact&=Finite(value);
                                if(i==0)samples[k,u]=value;
                                else row.evaluationExact&=SameColor(value,samples[k,u]);
                            }
                        }
                    }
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
                Need(row.loaded&&row.fieldExact&&row.bytesExact&&row.deleted&&row.keysExact&&row.keyCount==9&&row.evaluationExact);
                Need(row.present==(i==1)&&row.objectExact==(i==1)&&row.rawExact==(i==1)&&row.tupleExact==(i==1));
            }
            pr.complete=true;
            File.WriteAllText(Path.Combine(dir,"projection-result.json"),JsonUtility.ToJson(pr));
            r.witnessLoaded=pr.rows.All(x=>x.loaded);
            r.witnessReferenceExact=pr.rows[1].objectExact&&pr.rows[1].rawExact&&pr.rows[1].tupleExact;
            r.witnessTupleUnchanged=pr.rows.All(x=>x.bytesExact);
'''
    declarations=r'''
    [Serializable] sealed class Entry { public int mode;public float[] rgb,alpha;public int[] ct,at; }
    [Serializable] sealed class ProjectionQuery { public string runId,scriptGuid,type2Sha,type3Sha,root; public string[] path,fields; public Entry[] entries; }
    [Serializable] sealed class ProjectionRow { public int arm,type,keyCount;public bool loaded,fieldExact,present,objectExact,rawExact,tupleExact,bytesExact,deleted,keysExact,evaluationExact; }
    static int Bits(float f)=>BitConverter.ToInt32(BitConverter.GetBytes(f),0);
    static bool Finite(float f)=>!float.IsNaN(f)&&!float.IsInfinity(f);
    static bool Finite(Color c)=>Finite(c.r)&&Finite(c.g)&&Finite(c.b)&&Finite(c.a);
    static bool SameColor(Color a,Color b)=>Bits(a.r)==Bits(b.r)&&Bits(a.g)==Bits(b.g)&&Bits(a.b)==Bits(b.b)&&Bits(a.a)==Bits(b.a);
    static bool KeysExact(Gradient g,Entry e){
        var c=g.colorKeys;var a=g.alphaKeys;
        return (int)g.mode==e.mode&&c.Length==e.ct.Length&&a.Length==e.at.Length&&
            c.SelectMany(x=>new[]{Bits(x.color.r),Bits(x.color.g),Bits(x.color.b)}).SequenceEqual(e.rgb.Select(Bits))&&
            a.Select(x=>Bits(x.alpha)).SequenceEqual(e.alpha.Select(Bits))&&
            c.Select(x=>Mathf.RoundToInt(x.time*65535f)).SequenceEqual(e.ct)&&a.Select(x=>Mathf.RoundToInt(x.time*65535f)).SequenceEqual(e.at);
    }
    [Serializable] sealed class ProjectionReport { public string runId;public bool complete;public System.Collections.Generic.List<ProjectionRow> rows=new System.Collections.Generic.List<ProjectionRow>(); }
'''
    return (src[:start]+body+src[end:]).replace("    public static void Run(){",declarations+"    public static void Run(){",1)

def pins(path):return list(fingerprint(path))
def stage(a):
    for prior,run,flag in ((a.nested_prior,48071395192,"authored_type2_nested_resolved"),(a.keys_prior,48072976075,"engine_roundtrip_exact")):
        p=old.jread(prior,1048576);need(p["run"]==run and p["conclusion"]=="success" and p["independent_aggregate_pass"] and p["cleanup_pass"] and p["observed"][flag],"combined_prior")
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
    three,two=projected(original,q,path,ep)
    old.write(root/FILES[0],three);old.write(root/FILES[1],two)
    old.dump(root/FILES[2],dict(runId=a.run,scriptGuid=GUID,path=list(path),type3Sha=delta.sha(three),type2Sha=delta.sha(two),root=q["root"],fields=q["fields"],entries=q["entries"]))
    editor=proj/old.EDITOR;editor.write_text(patch_editor(old.read(editor,1048576).decode()))
    (proj/old.WITNESS).write_bytes(authored_code(path,q))
    old.write(proj/META,("fileFormatVersion: 2\nguid: "+GUID+"\nMonoImporter:\n  externalObjects: {}\n  serializedVersion: 2\n  defaultReferences: []\n  executionOrder: 0\n  icon: {instanceID: 0}\n  userData: \n  assetBundleName: \n  assetBundleVariant: \n").encode())
    (proj/"Packages/manifest.json").write_bytes(toolchain.MANIFEST)
    s=old.jread(root/"stage-state.json")
    s["inputs"]={k:pins(proj/k) for k in (old.EDITOR,old.WITNESS,META,"Packages/manifest.json","ProjectSettings/ProjectVersion.txt")}
    s["private"].update({k:pins(root/k) for k in FILES})
    old.dump(root/"projection-state.json",s)
    need(not any((proj/"Assets").rglob("*.asset")) and not any((proj/"Assets").rglob("*.dll")),"stage_isolation")
    print("GT_COMBINED_DOCUMENT_PROJECTION_STAGED")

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
        need(set(x)=={"arm","type","loaded","fieldExact","present","objectExact","rawExact","tupleExact","bytesExact","deleted","keyCount","keysExact","evaluationExact"} and x["arm"]==i and x["type"]==(2 if i==1 else 3),"row_schema")
        need(all(x[k] is True for k in ("loaded","fieldExact","bytesExact","deleted","keysExact","evaluationExact")) and x["keyCount"]==9 and all(x[k] is (i==1) for k in ("present","objectExact","rawExact","tupleExact")),"row_outcome")
    doc=payload.native_doc(old.read(proj/old.NATIVE,2*old.SIZE+1048576),p["localId"])
    meta=payload.strict_yaml(old.read(proj/(old.NATIVE+".meta"),1048576))
    need(meta.get("guid")==p["guid"] and type(meta.get("NativeFormatImporter")) is dict and meta["NativeFormatImporter"].get("mainObjectFileID")==p["localId"],"native_meta")
    t=dict(m_Width=p["width"],m_Height=p["height"],m_TextureFormat=p["format"],m_MipCount=p["mips"],m_ImageCount=1,m_TextureDimension=2,m_CompleteImageSize=old.SIZE)
    raw=old.read(root/"texture.raw",old.SIZE)
    need(payload.native_compare(t,raw,doc,[old.SIZE])["export_full_mip_chain_exact"],"native_payload")
    t["m_TextureSettings"]={k:p["filter" if v=="filterMode" else v] for k,v,_,_ in payload.SAMPLER};t["m_TextureSettings"]["m_MipBias"]=p["bias"]
    need(payload.sampler(t,doc,native=True)==dict(sampler_fields_exact=6,sampler_fields_differ=0,sampler_fields_unproved=0),"native_sampler")
    pq=old.jread(root/FILES[2]);path=namepath(tuple(pq["path"]));three=old.read(root/FILES[0],boundary.LIMIT);two=old.read(root/FILES[1],boundary.LIMIT)
    q=old.jread(a.query);original=old.read(a.asset,boundary.LIMIT)
    need(all(pq[k]==q[k] for k in ("root","fields","entries")),"key_query")
    need(projected(original,q,path,(p["guid"],p["localId"],3))==(three,two),"projection_bytes")
    need(old.read(proj/old.WITNESS,1048576)==authored_code(path,q),"projection_code")
    return dict(scope="same_export_serialized_document_authored_combined_projection",rows=pr["rows"],one_byte_projection_delta=True,exact_original_coordinate=True,original_inputs_unchanged=True,
                diagnostic_script_guid_redirect=True,original_document_clone_loaded=True,active_gradient_arrays_exact=3,active_gradient_entries_exact=9,evaluation_samples_per_gradient=17,full_original_schema_verified=False,
                native_saved_payload_exact=True,native_saved_sampler_exact=True,native_meta_exact=True,pinned_toolchain_exact=True,authored_type2_nested_resolved=True,authored_type3_nested_null=True,
                original_gradient_asset_loaded=False,original_pointer_remapped=False,original_managed_code_executed=False,callback_safety_verified=False,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def q(self):return dict(root="root",fields=["a","b","c"])
    def test_same_root(self):
        v=authored_code(("root","tex"),self.q())
        self.assertIn(b"Texture2D @tex;",v);self.assertIn(b"Gradient[] @a;",v);self.assertNotIn(b"GTNestedGradientProjectionRoot",v)
    def test_distinct_root(self):self.assertIn(b"GTNestedGradientProjectionRoot @root;",authored_code(("other","tex"),self.q()))
    def test_collision(self):
        with self.assertRaises(ValueError):authored_code(("root","a"),self.q())
    def test_bad_name(self):
        with self.assertRaises(ValueError):authored_code(("root","bad\n"),self.q())
    def test_patch(self):
        x=Path("tools/gt_gradient_texture_native/GTGradientTextureNative.cs").read_text();y=patch_editor(x)
        self.assertIn("KeysExact(gradient,projection.entries[k])",y);self.assertIn("so.FindProperty(coordinate)",y);self.assertNotIn('string yaml="%YAML',y)
    def test_clone(self):
        import yaml
        k=dict(m_NumColorKeys=2,m_NumAlphaKeys=2,m_Mode=0,ctime0=0,ctime1=65535,atime0=0,atime1=65535,key0=dict(r=0.,g=0.,b=0.,a=0.),key1=dict(r=1.,g=1.,b=1.,a=1.))
        class Dumper(yaml.SafeDumper):
            def ignore_aliases(self,data):return True
        d=dict(m_Script=dict(fileID=11500000,guid="b"*32,type=3),root=dict(a=[k]*3,b=[k]*3,c=[k]*3,tex=dict(fileID=2800000,guid="a"*32,type=3)))
        raw=b"--- !u!114 &11400000\n"+yaml.dump({"MonoBehaviour":d},Dumper=Dumper).encode()
        e=dict(mode=0,rgb=[0.,0.,0.,1.,1.,1.],alpha=[0.,1.],ct=[0,65535],at=[0,65535])
        q=dict(self.q(),assetSha=delta.sha(raw),assetId=11400000,scriptGuid="b"*32,scriptId=11500000,scriptType=3,entries=[e]*9)
        one,two=projected(raw,q,("root","tex"),("a"*32,2800000,3))
        self.assertEqual(one.replace(GUID.encode(),b"b"*32),raw)
        self.assertEqual(sum(x!=y for x,y in zip(one,two)),1)
    def test_pin(self):
        with self.assertRaises(ValueError):projected(b"bad",dict(assetSha="0"*64),("root","tex"),("a"*32,2800000,3))

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("zip2","input-root","managed","capture","trace","query","asset","meta","prior","pointer-prior","project","coordinate","texture-prior","stage","native-private","editor","witness","toolchain-prior","projection-prior","nested-prior","keys-prior","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    if a.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_COMBINED_DOCUMENT_PROJECTION_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        if a.mode=="stage":stage(a)
        else:
            q=verify(a);old.dump(a.out,q);print("GT_COMBINED_DOCUMENT_PROJECTION_CENSUS "+json.dumps(q,sort_keys=True))
    except Exception as e:
        c=str(e);print("GT_COMBINED_DOCUMENT_PROJECTION_INCONCLUSIVE="+(c if re.fullmatch(r"[a-z0-9_]{1,80}",c) else "other"));raise SystemExit(2) from None
if __name__=="__main__":main()
