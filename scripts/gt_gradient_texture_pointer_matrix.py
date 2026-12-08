"""Fresh same-export native/PNG/native PPtr diagnostic; no original script load."""
import argparse
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from scripts import gt_gradient_texture_native_roundtrip as old
from scripts import gt_gradient_texture_payload_join as payload
from scripts import gt_gradient_external_pointer_join as join
from scripts import gt_gradient_original_import_boundary as boundary
from scripts.gt_zip2_payloads import fingerprint,safe

need=old.need
MATRIX="Assets/Editor/GTTexturePointerMatrix.cs"
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def patch_editor(s):
    a="public static class GTGradientTextureNative {"
    need(s.count(a)==1,"class_anchor");s=s.replace(a,"public static partial class GTGradientTextureNative {")
    a='Directory.GetFiles("Assets","*.cs",SearchOption.AllDirectories).Length==2'
    need(s.count(a)==1,"isolation_anchor");s=s.replace(a,a[:-1]+"3")
    start=s.index('            string yaml="%YAML 1.1')
    end=s.index('            r.bytes=q.rawBytes;',start)
    return s[:start]+'''            var matrix=RunMatrix(dir,q,loaded,sg);
            var first=matrix.rows.Single(x=>x.arm==0&&x.kind==1);
            r.witnessLoaded=first.witnessLoaded;
            r.witnessReferenceExact=first.referencePresent&&first.guidExact&&first.localIdExact&&first.objectExact&&first.rawExact;
            r.witnessTupleUnchanged=first.tupleUnchanged;
            r.sourcePinsAfterExact=Hash(query)==pin&&Hash(rawPath)==q.rawSha;
            Need(matrix.complete&&r.sourcePinsAfterExact);
'''+s[end:]

def stage(a):
    prior=old.jread(a.failure_prior)
    f=prior["observed"]["flags"]
    need(prior["run"]==48037379984 and prior["conclusion"]=="failure" and prior["cleanup_pass"] and prior["observed"]["phase"]==5 and f["nativeRawExact"] and f["unloadedAndReloaded"] and f["witnessLoaded"] and f["witnessTupleUnchanged"] and not f["witnessReferenceExact"],"failure_prior")
    old.stage(a)
    root=a.native_private;project=a.stage
    q=old.jread(root/"texture-query.json");original=old.jread(a.query)
    _,ep=join.exported_pointer(boundary.decode_asset(old.read(a.asset,boundary.LIMIT),original["assetId"]))
    need(ep==(q["guid"],q["localId"],q["pointerType"]),"pointer_tuple")
    png,meta=payload.meta_target(a.project,ep[0])
    need(png.suffix.lower()==".png" and payload.strict_yaml(old.read(meta,1048576)).get("guid")==ep[0],"png_identity")
    b=old.read(png,64*1024*1024);m=old.read(meta,1048576)
    need(b.startswith(b"\x89PNG\r\n\x1a\n") and fingerprint(png)==(len(b),old.sha(b)) and fingerprint(meta)==(len(m),old.sha(m)),"png_pin")
    old.write(root/"exported.png",b);old.write(root/"exported.png.meta",m)
    script=project/old.EDITOR;src=old.read(script,1048576)
    need(blob(src)=="c9b9b8bd60f6933c6422751f387b83c56515e4dd","editor_pin")
    script.write_text(patch_editor(src.decode("utf8")))
    old.write(project/MATRIX,old.read(a.matrix,1048576))
    pins=old.jread(root/"stage-state.json");pins["inputs"][old.EDITOR]=list(fingerprint(script));pins["inputs"][MATRIX]=list(fingerprint(project/MATRIX))
    for k in ("exported.png","exported.png.meta"):pins["private"][k]=list(fingerprint(root/k))
    old.dump(root/"matrix-stage-state.json",pins)
    print("GT_GRADIENT_TEXTURE_POINTER_MATRIX_STAGED=3")

def analyze(r,p):
    need(set(r)=={"runId","complete","originalPPtrUnchanged","originalPngPinsExact","nativeFilesRestored","sourcePinsExact","targets","rows"},"matrix_schema")
    need(r["runId"]==p["runId"] and all(r[k] is True for k in ("complete","originalPPtrUnchanged","originalPngPinsExact","nativeFilesRestored","sourcePinsExact")),"matrix_complete")
    ts=r["targets"];rs=r["rows"]
    need(len(ts)==3 and len(rs)==9,"matrix_population")
    tf=("native","loaded","guidExact","localIdExact","mainAsset","rawReadable","rawExact","descriptorExact","samplerExact","colorSpaceExact")
    rf=("witnessLoaded","referencePresent","guidExact","localIdExact","objectExact","rawReadable","rawExact","tupleUnchanged","deleted")
    for i,t in enumerate(ts):
        need(set(t)=={"arm","width","height","mips","format","serializerType",*tf} and t["arm"]==i and t["native"]==(i!=1),"target_schema")
        need(all(type(t[k]) is bool for k in tf) and all(t[k] for k in ("loaded","guidExact","localIdExact","mainAsset")),"target_identity")
        need(all(type(t[k]) is int and 0<t[k]<=65536 for k in ("width","height","mips","format")) and t["serializerType"] in (2,3),"target_descriptor")
        if i!=1:need(all(t[k] for k in ("rawReadable","rawExact","descriptorExact","samplerExact","colorSpaceExact")) and (t["width"],t["height"],t["mips"],t["format"])==(4096,2048,1,10),"native_replay")
    for i,row in enumerate(rs):
        arm,kind=divmod(i,3)
        need(set(row)=={"arm","kind","serializedType",*rf} and (row["arm"],row["kind"],row["serializedType"])==(arm,kind,(ts[arm]["serializerType"],3,2)[kind]),"row_schema")
        need(all(type(row[k]) is bool for k in rf) and all(row[k] for k in ("witnessLoaded","tupleUnchanged","deleted")),"witness_census")
        need(not any(row[k] for k in ("guidExact","localIdExact","objectExact","rawReadable","rawExact")) or row["referencePresent"],"reference_partition")
        need(not row["rawExact"] or row["rawReadable"],"raw_partition")
        if kind==0:need(all(row[k] for k in ("referencePresent","guidExact","localIdExact","objectExact")),"serializer_positive")
    def resolves(row):return all(row[k] for k in ("referencePresent","guidExact","localIdExact","objectExact"))
    a,b,c=[[resolves(rs[i*3+j]) for j in range(3)] for i in range(3)]
    replay=all({k:v for k,v in rs[j].items() if k!="arm"}=={k:v for k,v in rs[6+j].items() if k!="arm"} for j in range(3)) and {k:v for k,v in ts[0].items() if k!="arm"}=={k:v for k,v in ts[2].items() if k!="arm"}
    return dict(scope="original_referenced_texture_native_png_native_authored_pptr_type_matrix",targets=ts,rows=rs,
        native_replay_exact=replay,original_type3_native_resolved=a[1] and c[1],original_type3_png_resolved=b[1],
        native_type2_resolved=a[2] and c[2],png_type2_resolved=b[2],
        native_importer_type_mismatch_observed=bool(replay and not a[1] and a[2] and b[1] and ts[0]["serializerType"]==ts[2]["serializerType"]==2 and ts[1]["serializerType"]==3),
        original_pointer_remapped=False,original_gradient_asset_loaded=False,callback_safety_verified=False,actual_android_rendering_verified=False,production=False,device=False,XAPK=False)

def verify(a):
    root=a.native_private;proj=a.stage;p=old.jread(root/"texture-query.json");s=old.jread(root/"matrix-stage-state.json")
    need(s["run"]==p["runId"]==a.run,"run_identity")
    need(all(list(fingerprint(root/k))==v for k,v in s["private"].items()),"private_drift")
    need(all(list(fingerprint(proj/k))==v for k,v in s["inputs"].items()),"project_input_drift")
    need(all(list(fingerprint(v))==s["original"][k] for k,v in (("asset",a.asset),("meta",a.meta),("query",a.query))),"original_gradient_drift")
    e=old.jread(root/"texture-result.json");need(e["phase"]==0 and e["completed"] and e["sourcePinsAfterExact"] and e["nativeRawExact"] and e["unloadedAndReloaded"] and e["nativeGuidExact"] and e["nativeLocalIdExact"],"native_editor_replay")
    need(old.read(root/"editor-output-private",1024).decode().strip()==a.run,"guard")
    q=analyze(old.jread(root/"pointer-matrix-result.json"),p)
    need(not (proj/"Assets/GTExportedTexture.png").exists() and not (proj/"Assets/GTExportedTexture.png.meta").exists() and not (proj/"Assets/GTMatrixWitness.asset").exists() and not any((proj/"Assets").rglob("*.dll")),"isolation")
    # Keep independent raw-YAML status separate from successful Editor reload.
    q["native_saved_payload_exact"]=False;q["native_saved_sampler_exact"]=False
    try:
        d=payload.native_doc(old.read(proj/old.NATIVE,2*old.SIZE+1048576),p["localId"])
        meta=payload.strict_yaml(old.read(proj/(old.NATIVE+".meta"),1048576))
        need(meta.get("guid")==p["guid"] and type(meta.get("NativeFormatImporter")) is dict,"native_meta")
        t=dict(m_Width=p["width"],m_Height=p["height"],m_TextureFormat=p["format"],m_MipCount=p["mips"],m_ImageCount=1,m_TextureDimension=2,m_CompleteImageSize=old.SIZE)
        q["native_saved_payload_exact"]=payload.native_compare(t,old.read(root/"texture.raw",old.SIZE),d,[old.SIZE])["export_full_mip_chain_exact"]
        t["m_TextureSettings"]={k:p["filter" if v=="filterMode" else v] for k,v,_,_ in payload.SAMPLER};t["m_TextureSettings"]["m_MipBias"]=p["bias"]
        q["native_saved_sampler_exact"]=payload.sampler(t,d,native=True)==dict(sampler_fields_exact=6,sampler_fields_differ=0,sampler_fields_unproved=0)
    except Exception:pass
    q["original_gradient_input_unchanged"]=True;q["private_png_inputs_unchanged"]=True
    return q

class Controls(unittest.TestCase):
    def test_patch(self):
        s=Path("tools/gt_gradient_texture_native/GTGradientTextureNative.cs").read_text();p=patch_editor(s)
        self.assertIn("public static partial class",p);self.assertIn("Length==3&&Directory.GetFiles",p);self.assertIn("RunMatrix(dir,q,loaded,sg)",p);self.assertNotIn('string yaml="%YAML',p)
    def data(self):
        ts=[];rs=[]
        for arm in range(3):
            native=arm!=1;type_=2 if native else 3
            ts.append(dict(arm=arm,width=4096,height=2048,mips=1,format=10,serializerType=type_,native=native,loaded=True,guidExact=True,localIdExact=True,mainAsset=True,rawReadable=True,rawExact=True,descriptorExact=True,samplerExact=True,colorSpaceExact=True))
            for kind,t in enumerate((type_,3,2)):
                x=t==type_
                rs.append(dict(arm=arm,kind=kind,serializedType=t,witnessLoaded=True,referencePresent=x,guidExact=x,localIdExact=x,objectExact=x,rawReadable=x,rawExact=x,tupleUnchanged=True,deleted=True))
        return dict(runId="a",complete=True,originalPPtrUnchanged=True,originalPngPinsExact=True,nativeFilesRestored=True,sourcePinsExact=True,targets=ts,rows=rs)
    def test_mismatch(self):self.assertTrue(analyze(self.data(),{"runId":"a"})["native_importer_type_mismatch_observed"])
    def test_not_replayed(self):
        r=self.data();r["rows"][7].update(referencePresent=True)
        self.assertFalse(analyze(r,{"runId":"a"})["native_importer_type_mismatch_observed"])
    def test_missing(self):
        r=self.data();r["rows"].pop()
        with self.assertRaisesRegex(ValueError,"matrix_population"):analyze(r,{"runId":"a"})
    def test_wrong_type(self):
        r=self.data();r["rows"][1]["serializedType"]=2
        with self.assertRaisesRegex(ValueError,"row_schema"):analyze(r,{"runId":"a"})
    def test_false_positive(self):
        r=self.data();r["rows"][0]["objectExact"]=False
        with self.assertRaisesRegex(ValueError,"serializer_positive"):analyze(r,{"runId":"a"})
    def test_source_drift(self):
        r=self.data();r["originalPngPinsExact"]=False
        with self.assertRaisesRegex(ValueError,"matrix_complete"):analyze(r,{"runId":"a"})
    def test_not_type_only(self):
        r=self.data();r["rows"][4].update(referencePresent=False,guidExact=False,localIdExact=False,objectExact=False,rawReadable=False,rawExact=False)
        self.assertFalse(analyze(r,{"runId":"a"})["native_importer_type_mismatch_observed"])

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("zip2","input-root","managed","capture","trace","query","asset","meta","prior","pointer-prior","project","coordinate","texture-prior","stage","native-private","editor","witness","out","matrix","failure-prior"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    if a.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_GRADIENT_TEXTURE_POINTER_MATRIX_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        if a.mode=="stage":stage(a);return
        q=verify(a);old.dump(a.out,q);print("GT_GRADIENT_TEXTURE_POINTER_MATRIX_CENSUS "+json.dumps(q,sort_keys=True))
    except Exception as e:
        import re
        s=str(e);print("GT_GRADIENT_TEXTURE_POINTER_MATRIX_INCONCLUSIVE="+(s if re.fullmatch(r"[a-z0-9_]{1,80}",s) else "other"));raise SystemExit(2) from None
if __name__=="__main__":main()
