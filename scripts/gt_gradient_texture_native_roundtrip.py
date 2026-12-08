"""Isolated exact referenced BC1 texture persistence, no original script execution.

Only source-authenticated bytes and source sampler descriptor enter the
disposable Unity project. The authored witness tests the unchanged exported
PPtr tuple, not the original Gradient object's loading or callbacks.
"""
import argparse
import json
import math
import re
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts import gt_gradient_texture_payload_join as payload
from scripts import gt_gradient_original_import_boundary as boundary
from scripts import gt_gradient_export_join as export
from scripts import gt_gradient_external_pointer_join as join
from scripts.gt_zip2_payloads import safe,fingerprint

need=boundary.need
SIZE=4194304
FIELDS=("filter","aniso","wrapU","wrapV","wrapW","bias")
EDITOR="Assets/Editor/GTGradientTextureNative.cs"
WITNESS="Assets/GTTextureReferenceWitness.cs"
NATIVE="Assets/GTReferencedTexture.asset"
FLAGS=("guardVerified","sourcePinsExact","projectIsolated","textureConstructed","rawBeforeSaveExact","descriptorBeforeSaveExact","samplerBeforeSaveExact",
       "temporarySaved","temporaryGuidDistinct","nativeMetaRebound","nativeImported","nativeGuidExact","nativeLocalIdExact","nativeMainAsset",
       "nativeRawExact","nativeDescriptorExact","nativeSamplerExact","nativeColorSpaceExact","nativeNameExact","unloadedAndReloaded",
       "witnessScriptExact","witnessLoaded","witnessReferenceExact","witnessTupleUnchanged","sourcePinsAfterExact","completed")

def read(p,n=65536):return payload.read(p,n)
def sha(b):return payload.sha(b)
def jread(p,n=65536):return payload.jread(p,n)
def write(p,b):
    safe(p.parent)
    with p.open("xb") as f:f.write(b)
def dump(p,q):write(p,(json.dumps(q,sort_keys=True)+"\n").encode())
def config(t,raw,ep,run):
    need(ep[1:]==(2800000,3) and boundary.GUID.fullmatch(ep[0]) and int(ep[0],16)!=0,"pointer_tuple")
    need((t["m_Width"],t["m_Height"],t["m_MipCount"],t["m_TextureFormat"],t["m_CompleteImageSize"])==(4096,2048,1,10,SIZE) and len(raw)==SIZE,"source_descriptor")
    s=t["m_TextureSettings"];out={}
    for key,label,lo,hi in payload.SAMPLER:
        need(payload.integer(s.get(key),lo,hi),"sampler_range")
        out["filter" if label=="filterMode" else label]=s[key]
    x=s["m_MipBias"];need(type(x) in (float,int) and math.isfinite(x) and abs(x)<=32,"bias_range")
    name=t.get("m_Name")
    need(type(name) is str and 0<len(name)<=512 and not any(ord(c)<32 for c in name),"source_name")
    need(payload.integer(t.get("m_ColorSpace"),0,1),"source_color_space")
    out.update(bias=float(x),name=name,runId=run,width=4096,height=2048,mips=1,format=10,
               srgb=t["m_ColorSpace"]==1,guid=ep[0],localId=ep[1],pointerType=ep[2],rawSha=sha(raw),rawBytes=len(raw))
    return out

def stage(a):
    prev=jread(a.texture_prior)
    need(prev["run"]==48032629731 and prev["conclusion"]=="success" and prev["cleanup_pass"] and prev["independent_aggregate_pass"],"texture_prior")
    collected={}
    p0=payload.payload;s0=payload.sampler
    def keep_payload(*args):
        need("raw" not in collected,"payload_population")
        r=p0(*args);collected["raw"]=r[0];collected["tree"]=args[0];return r
    def keep_sampler(*args,**kwargs):
        need("sampler" not in collected,"sampler_population")
        r=s0(*args,**kwargs);collected["sampler"]=r;return r
    # The earlier public receipt remains unchanged; obtain the private
    # coordinate in this fresh original-source replay rather than persist it.
    with patch.object(payload,"payload",keep_payload),patch.object(payload,"sampler",keep_sampler):
        observed=payload.audit(a)
    need(observed==prev["observed"]["texture"] and observed["png_top_mip_rgba8_exact"] and observed["source_full_mip_layout_exact"] and observed["sampler_fields_exact"]==6,"texture_replay")
    q=jread(a.query);raw=collected["raw"];t=collected["tree"]
    _,ep=join.exported_pointer(boundary.decode_asset(read(a.asset,boundary.LIMIT),q["assetId"]))
    need(q["runId"]==a.run,"run_identity")
    p=config(t,raw,ep,a.run)
    need(not a.stage.exists() and not a.native_private.exists(),"fresh_stage")
    a.stage.mkdir(mode=0o700);a.native_private.mkdir(mode=0o700)
    for d in ("Assets/Editor","Packages","ProjectSettings"):(a.stage/d).mkdir(parents=True)
    for name,src in ((EDITOR,a.editor),(WITNESS,a.witness)):
        write(a.stage/name,read(src,1048576))
    # No source or plugin assembly in the isolated project.
    dump(a.stage/"Packages/manifest.json",{"dependencies":{}})
    write(a.stage/"ProjectSettings/ProjectVersion.txt",b"m_EditorVersion: 2021.3.45f2\n")
    write(a.native_private/"texture.raw",raw)
    dump(a.native_private/"texture-query.json",p)
    original={k:list(fingerprint(v)) for k,v in (("asset",a.asset),("meta",a.meta),("query",a.query))}
    inputs={x:list(fingerprint(a.stage/x)) for x in (EDITOR,WITNESS,"Packages/manifest.json","ProjectSettings/ProjectVersion.txt")}
    private={k:list(fingerprint(a.native_private/k)) for k in ("texture.raw","texture-query.json")}
    dump(a.native_private/"stage-state.json",dict(run=a.run,original=original,inputs=inputs,private=private))
    print("GT_GRADIENT_NATIVE_TEXTURE_STAGED=1")

def verify(a):
    p=jread(a.native_private/"texture-query.json");s=jread(a.native_private/"stage-state.json")
    need(s["run"]==p["runId"]==a.run,"run_identity")
    need(all(list(fingerprint(a.native_private/k))==v for k,v in s["private"].items()),"private_drift")
    need(all(list(fingerprint(a.stage/k))==v for k,v in s["inputs"].items()),"project_input_drift")
    need(all(list(fingerprint(v))==s["original"][k] for k,v in (("asset",a.asset),("meta",a.meta),("query",a.query))),"original_gradient_drift")
    r=jread(a.native_private/"texture-result.json")
    need(set(r)=={"runId","unityVersion","phase","bytes","mips",*FLAGS},"editor_schema")
    need(r["runId"]==a.run and r["unityVersion"]=="2021.3.45f2" and r["phase"]==0 and r["bytes"]==SIZE and r["mips"]==1 and all(r[k] is True for k in FLAGS),"editor_result")
    need(read(a.native_private/"editor-output-private",1024).decode().strip()==a.run,"guard")
    asset=a.stage/NATIVE;meta=a.stage/(NATIVE+".meta")
    d=payload.native_doc(read(asset,2*SIZE+1048576),p["localId"])
    m=payload.strict_yaml(read(meta,1048576))
    need(m.get("guid")==p["guid"] and type(m.get("NativeFormatImporter")) is dict and m["NativeFormatImporter"].get("mainObjectFileID")==p["localId"],"native_meta")
    t=dict(m_Width=p["width"],m_Height=p["height"],m_TextureFormat=p["format"],m_MipCount=p["mips"],m_ImageCount=1,m_TextureDimension=2,m_CompleteImageSize=SIZE)
    raw=read(a.native_private/"texture.raw",SIZE)
    need(payload.native_compare(t,raw,d,[SIZE])["export_full_mip_chain_exact"],"native_saved_payload")
    t["m_TextureSettings"]={k:p["filter" if v=="filterMode" else v] for k,v,_,_ in payload.SAMPLER}
    t["m_TextureSettings"]["m_MipBias"]=p["bias"]
    need(payload.sampler(t,d,native=True)==dict(sampler_fields_exact=6,sampler_fields_differ=0,sampler_fields_unproved=0),"native_saved_sampler")
    need(type(d.get("m_ColorSpace")) is int and d["m_ColorSpace"]==int(p["srgb"]) and d.get("m_Name")==p["name"],"native_saved_descriptor")
    need(not (a.stage/"Assets/GTTemporaryTexture.asset").exists() and not (a.stage/"Assets/GTTemporaryTexture.asset.meta").exists(),"temporary_asset")
    # The original Gradient asset was never copied into Assets.
    need(not any((a.stage/"Assets").rglob("GTGradientOriginal.asset")) and not any((a.stage/"Assets").rglob("*.dll")),"project_isolation")
    return dict(scope="isolated_original_referenced_bc1_texture_native_persistence_and_authored_pointer_witness",
        exact_source_texture_replay=True,original_gradient_input_unchanged=True,original_texture_payload_bytes=SIZE,original_texture_mip_count=1,
        native_saved_payload_exact=True,native_reload_payload_exact=True,native_sampler_fields_exact=6,native_color_space_exact=True,
        original_export_guid_localid_exact=True,authored_same_export_pptr_tuple_resolved=True,texture_native_roundtrip_verified=True,
        original_gradient_asset_loaded=False,rebuilt_original_managed_field_verified=False,callback_safety_verified=False,
        actual_game_rendering_verified=False,actual_android_gpu_verified=False,production=False,device=False,XAPK=False)

class Controls(unittest.TestCase):
    def tree(self):
        s={k:lo for k,v,lo,hi in payload.SAMPLER};s["m_MipBias"]=0.0
        return dict(m_Width=4096,m_Height=2048,m_MipCount=1,m_TextureFormat=10,m_CompleteImageSize=SIZE,m_TextureSettings=s,m_Name="fixture",m_ColorSpace=1)
    def test_config(self):
        q=config(self.tree(),bytes(SIZE),("a"*32,2800000,3),"fixture");self.assertTrue(q["srgb"]);self.assertEqual(q["rawBytes"],SIZE)
    def test_pointer_type(self):
        with self.assertRaisesRegex(ValueError,"pointer_tuple"):config(self.tree(),bytes(SIZE),("a"*32,2800000,2),"fixture")
    def test_pointer_id(self):
        with self.assertRaisesRegex(ValueError,"pointer_tuple"):config(self.tree(),bytes(SIZE),("a"*32,1,3),"fixture")
    def test_source_format(self):
        t=self.tree();t["m_TextureFormat"]=12
        with self.assertRaisesRegex(ValueError,"source_descriptor"):config(t,bytes(SIZE),("a"*32,2800000,3),"fixture")
    def test_source_extent(self):
        with self.assertRaisesRegex(ValueError,"source_descriptor"):config(self.tree(),b"a",("a"*32,2800000,3),"fixture")
    def test_sampler(self):
        t=self.tree();t["m_TextureSettings"]["m_Aniso"]=17
        with self.assertRaisesRegex(ValueError,"sampler_range"):config(t,bytes(SIZE),("a"*32,2800000,3),"fixture")
    def test_bias(self):
        t=self.tree();t["m_TextureSettings"]["m_MipBias"]=float("nan")
        with self.assertRaisesRegex(ValueError,"bias_range"):config(t,bytes(SIZE),("a"*32,2800000,3),"fixture")
    def test_color(self):
        t=self.tree();t["m_ColorSpace"]=2
        with self.assertRaisesRegex(ValueError,"source_color_space"):config(t,bytes(SIZE),("a"*32,2800000,3),"fixture")
    def test_exclusive_write(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"x";write(p,b"one")
            with self.assertRaises(FileExistsError):write(p,b"two")
            self.assertEqual(p.read_bytes(),b"one")

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("selftest","stage","verify"))
    for k in ("zip2","input-root","managed","capture","trace","query","asset","meta","prior","pointer-prior","project","coordinate","texture-prior","stage","native-private","editor","witness","out"):p.add_argument("--"+k,type=Path)
    p.add_argument("--run");a=p.parse_args()
    if a.mode=="selftest":
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_GRADIENT_NATIVE_TEXTURE_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        if a.mode=="stage":stage(a);return
        q=verify(a);dump(a.out,q);print("GT_GRADIENT_NATIVE_TEXTURE_CENSUS "+json.dumps(q,sort_keys=True))
    except Exception as e:
        s=str(e);print("GT_GRADIENT_NATIVE_TEXTURE_INCONCLUSIVE="+(s if re.fullmatch(r"[a-z0-9_]{1,80}",s) else "other"));raise SystemExit(2) from None
if __name__=="__main__":main()
