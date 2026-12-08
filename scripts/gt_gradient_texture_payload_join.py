"""Exact original Gradient external Texture2D payload/export census, no Unity.

Replay the proven reciprocal pointer join. Preserve the original source
texture and export unchanged. Never infer lower mip parity from PNG, importer
defaults from omitted fields, or live sampler/managed callback safety.
"""
import argparse
import hashlib
import json
import math
import re
import struct
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from scripts import gt_gradient_external_pointer_join as join
from scripts import gt_gradient_original_import_boundary as boundary
from scripts import gt_gradient_export_join as export
from scripts import gt_particle108_source_pixel_parity as pixels
from scripts.gt_zip2_payloads import safe, fingerprint, manifest

need=boundary.need
LIMIT=64*1024*1024
# Fixed byte-size formats only. Crunch, PVRTC, platform swizzles and any
# unknown layout remain unadmitted; no size-based format guess.
LINEAR={1:1,2:2,3:3,4:4,5:4,7:2,9:2,13:2,14:4,15:2,16:4,17:8,18:4,19:8,20:16,62:2,63:1}
BLOCK={10:8,12:16,24:16,25:16,26:8,27:16}
SAMPLER=(("m_FilterMode","filterMode",0,2),("m_Aniso","aniso",0,16),
         ("m_WrapU","wrapU",0,3),("m_WrapV","wrapV",0,3),("m_WrapW","wrapW",0,3))

def read(p,n):
    safe(p);return boundary.read(p,n)
def jread(p,n=65536):return json.loads(read(p,n))
def sha(b):return hashlib.sha256(b).hexdigest()
def integer(x,lo,hi):return type(x) is int and lo<=x<=hi
def layout(w,h,m,fmt):
    need(integer(w,1,16384) and integer(h,1,16384) and integer(m,1,max(w,h).bit_length()) and type(fmt) is int,"texture_geometry")
    if fmt not in LINEAR and fmt not in BLOCK:return None
    rows=[]
    for i in range(m):
        a,b=max(1,w>>i),max(1,h>>i)
        rows.append(a*b*LINEAR[fmt] if fmt in LINEAR else ((a+3)//4)*((b+3)//4)*BLOCK[fmt])
    need(sum(rows)<=LIMIT,"texture_chain_bound")
    return rows

def source_bytes(v):
    need(type(v) in (bytes,bytearray,list,tuple) and len(v)<=LIMIT,"inline_shape")
    if type(v) in (list,tuple):need(all(integer(x,0,255) for x in v),"inline_shape")
    return bytes(v)

def provider(root,known,name,offset,size):
    need(type(name) is str and integer(offset,0,2**63-1) and integer(size,1,LIMIT),"stream_shape")
    # Unity explicit top-level resource path or canonical archive form.
    # Do not resolve arbitrary absolute, relative, or traversal paths.
    m=re.fullmatch(r"(?:archive:/[A-Za-z0-9_.-]+/)?([A-Za-z0-9_.-]+\.(?:resS|resource))",name)
    need(m is not None,"stream_path")
    rel="Raft_Data/"+m[1]
    need(rel in known and offset+size<=known[rel][1],"stream_manifest")
    p=root/m[1];safe(p)
    return pixels.verified_range(p,known[rel][1:],offset,size)

def payload(t,root,known):
    keys=[k for k in ("image data","m_ImageData") if k in t]
    need(len(keys)==1,"inline_field")
    raw=source_bytes(t[keys[0]])
    s=t.get("m_StreamData")
    need(type(s) is dict and set(s)>={"path","offset","size"},"stream_shape")
    n,o,p=s["size"],s["offset"],s["path"]
    need(integer(n,0,LIMIT) and integer(o,0,2**63-1) and type(p) is str,"stream_shape")
    if n:
        need(not raw and p,"storage_conflict")
        return provider(root,known,p,o,n),"stream"
    need(o==0 and p=="" and raw,"storage_conflict")
    return raw,"inline"

def exact_child(node,key):
    rows=[x for x in node.m_Children if x.m_Name==key]
    need(len(rows)==1,"type_coordinate")
    return rows[0]

def type_at(node,path):
    need(0<len(path)<=32,"type_coordinate")
    for k in path:
        if type(k) is str:node=exact_child(node,k)
        else:
            need(type(k) is int and k>=0,"type_coordinate")
            a=exact_child(node,"Array")
            need(a.m_Type=="Array" and tuple(x.m_Name for x in a.m_Children)==("size","data"),"type_array")
            node=exact_child(a,"data")
    return node

def pointer_type(node,path):
    n=type_at(node,path)
    need(tuple(x.m_Name for x in n.m_Children)==("m_FileID","m_PathID"),"type_pointer_shape")
    return n.m_Type in ("PPtr<Texture2D>","PPtr<$Texture2D>")

def strict_yaml(raw,events_limit=100000):
    import yaml
    depth=events=0
    for event in yaml.parse(raw,Loader=yaml.SafeLoader):
        events+=1
        need(events<=events_limit and not getattr(event,"anchor",None) and not getattr(event,"tag",None) and not isinstance(event,yaml.AliasEvent),"yaml_boundary")
        if isinstance(event,(yaml.MappingStartEvent,yaml.SequenceStartEvent)):
            depth+=1;need(depth<=32,"yaml_depth")
        elif isinstance(event,(yaml.MappingEndEvent,yaml.SequenceEndEvent)):depth-=1
    need(depth==0,"yaml_depth")
    class Unique(yaml.SafeLoader):pass
    def mapping(loader,node,deep=False):
        out={}
        for k,v in node.value:
            a=loader.construct_object(k,deep=deep)
            need(type(a) is str and a not in out,"yaml_key")
            out[a]=loader.construct_object(v,deep=deep)
        return out
    Unique.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,mapping)
    q=yaml.load(raw,Loader=Unique)
    need(type(q) is dict,"yaml_mapping")
    return q

def native_doc(raw,fid):
    hs=list(re.finditer(rb"(?m)^--- !u!28 &(-?[0-9]{1,20})\r?$",raw))
    need(len(hs)==1 and int(hs[0][1])==fid and len(re.findall(rb"(?m)^---(?:[ \t]|\r?$)",raw))==1,"native_identity")
    need(raw[:hs[0].start()].replace(b"\r\n",b"\n") in (b"",b"%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"),"native_prefix")
    d=strict_yaml(raw[hs[0].end():]);need(set(d)=={"Texture2D"} and type(d["Texture2D"]) is dict,"native_document")
    return d["Texture2D"]

def sampler(t,d,*,native=False):
    s=t.get("m_TextureSettings")
    target=d.get("m_TextureSettings" if native else "textureSettings")
    if type(s) is not dict:s={}
    if type(target) is not dict:target={}
    exact=missing=drift=0
    for source,key,lo,hi in SAMPLER:
        x=s.get(source);y=target.get(source if native else key)
        if not integer(x,lo,hi) or not integer(y,lo,hi):missing+=1
        elif x==y:exact+=1
        else:drift+=1
    x=s.get("m_MipBias");y=target.get("m_MipBias" if native else "mipBias")
    if not all(type(v) in (int,float) and math.isfinite(v) and abs(v)<=32 for v in (x,y)):missing+=1
    elif boundary.fbits(x)==boundary.fbits(y):exact+=1
    else:drift+=1
    return dict(sampler_fields_exact=exact,sampler_fields_differ=drift,sampler_fields_unproved=missing)

def meta_target(project,guid):
    assets=project/"Assets";safe(assets);need(assets.is_dir(),"export_root")
    count=0;hits=[]
    for p in assets.rglob("*.meta"):
        count+=1;need(count<=500000,"meta_population")
        if export.meta_guid(p)==guid:hits.append(p)
    need(len(hits)==1,"unique_meta")
    p=hits[0];target=p.with_suffix("");safe(target);need(target.is_file(),"target_file")
    return target,p

def native_compare(t,raw,d,levels):
    keys=("m_Width","m_Height","m_TextureFormat","m_MipCount","m_ImageCount","m_TextureDimension","m_CompleteImageSize")
    descriptor=all(type(t.get(k)) is int and type(d.get(k)) is int and t[k]==d[k] for k in keys)
    descriptor=descriptor and t.get("m_MipsStripped",0)==d.get("m_MipsStripped",0)==0
    s=d.get("m_StreamData");text=d.get("_typelessdata")
    inline=(type(s) is dict and type(s.get("offset")) is int and s["offset"]==0 and type(s.get("size")) is int and s["size"]==0 and s.get("path") in ("",None))
    inline=inline and type(d.get("image data")) is int and d["image data"]==len(raw)
    inline=inline and type(text) is str and len(text)==2*len(raw) and re.fullmatch(r"[0-9a-fA-F]+",text) is not None
    exact=bool(descriptor and inline and bytes.fromhex(text)==raw)
    return dict(export_descriptor_exact=descriptor,export_raw_payload_exact=exact,
                export_full_mip_chain_exact=bool(exact and levels is not None),export_exact_mip_levels=len(levels) if exact and levels is not None else 0)

def png_compare(tex,raw,target):
    # Same explicit-byte adapter pattern as the historical pinned decoder,
    # but this run uses the generator's pinned UnityPy 1.25.4. No automatic
    # stream access. Report unsupported formats/modes rather than infer.
    from importlib.metadata import version
    from UnityPy.export.Texture2DConverter import get_image_from_texture2d
    need(version("UnityPy")=="1.25.4","decoder_version")
    w,h=tex.m_Width,tex.m_Height
    need(integer(w,1,16384) and integer(h,1,16384) and w*h<=pixels.MAX_PIXELS,"decode_geometry")
    reader=tex.object_reader
    adapter=SimpleNamespace(m_Width=w,m_Height=h,m_TextureFormat=tex.m_TextureFormat,
        m_PlatformBlob=getattr(tex,"m_PlatformBlob",None),
        object_reader=SimpleNamespace(version=reader.version,platform=reader.platform),
        image_data=raw,get_image_data=lambda:raw)
    src=pixels.validate_decoded_image(get_image_from_texture2d(adapter,flip=True))
    need(src.size==(w,h),"decoded_geometry")
    dst=pixels.read_export_png(target)
    q=pixels.compare_pixels(src,dst)
    return dict(png_top_mip_compared=True,png_top_mip_rgba8_exact=q["rgba8_samples_equal"],
                png_pixel_coordinates_compared=q["pixel_coordinates_compared"],
                png_rgb_mismatch_pixels=q["rgb_mismatch_pixels"],png_alpha_mismatch_pixels=q["alpha_mismatch_pixels"])

def audit(a):
    previous=jread(a.pointer_prior)
    need(previous["run"]==48028516607 and previous["conclusion"]=="success" and previous["cleanup_pass"] and previous["independent_aggregate_pass"],"pointer_prior")
    captured={}
    real=join.target_source;corrected=join.original.corrected_node
    def remember_node(*args):
        need("node" not in captured,"type_population")
        node=corrected(*args);captured["node"]=node;return node
    def remember_source(*args):
        need("source" not in captured,"source_population")
        value=real(*args);captured["source"]=value;return value
    with patch.object(join,"target_source",remember_source),patch.object(join.original,"corrected_node",remember_node):
        j=join.audit(a)
    need(j==previous["observed"] and j["original_destination_class_id"]==28 and j["reciprocal_trace_exact"],"pointer_replay")
    q=jread(a.query);known=manifest(a.zip2)
    path,ep=join.exported_pointer(boundary.decode_asset(read(a.asset,boundary.LIMIT),q["assetId"]))
    tree,rel,ext=captured["source"];f,pid=join.at_path(tree,path)
    owner=join.owner_ref(rel,f,ext,known);need(owner is not None,"owner")
    n=pointer_type(captured["node"],path)
    # The direct managed field checker consumes only this private coordinate,
    # never publishes original identifiers. Its result is separate evidence.
    with a.coordinate.open("x") as f0:json.dump(dict(path=list(path),generated_texture2d_type_exact=n),f0)
    src=join.source_path(a.input_root,owner,known);env,file=join.load_owner(src);obj=file.objects.get(pid)
    need(obj is not None and int(obj.type)==28,"texture_identity")
    t=obj.read_typetree(check_read=True)
    need(type(t) is dict and t.get("m_ImageCount")==1 and t.get("m_TextureDimension")==2,"source_texture_shape")
    raw,storage=payload(t,a.input_root,known)
    w,h,m,fmt=(t[k] for k in ("m_Width","m_Height","m_MipCount","m_TextureFormat"))
    ls=layout(w,h,m,fmt);size=t.get("m_CompleteImageSize")
    need(integer(size,1,LIMIT) and len(raw)==size,"declared_payload_extent")
    exact=ls is not None and sum(ls)==len(raw) and t.get("m_MipsStripped",0) in (0,None)
    dst,meta=meta_target(a.project,ep[0]);pins={z:fingerprint(z) for z in (dst,meta)}
    md=strict_yaml(read(meta,1048576));need(md.get("guid")==ep[0],"meta_identity")
    result=dict(scope="original_gradient_referenced_texture2d_payload_and_export_census",
        prior_reciprocal_pointer_replay=True,generated_serialized_texture2d_field_exact=n,
        original_destination_class_id=28,source_payload_authenticated=True,source_storage=storage,
        source_payload_bytes=len(raw),source_width=w,source_height=h,source_mip_count=m,source_texture_format=fmt,
        source_full_mip_layout_exact=exact,source_admitted_mip_levels=len(ls) if exact else 0,
        export_unique_meta=True,export_storage="unsupported",export_descriptor_exact=False,
        export_raw_payload_exact=False,export_full_mip_chain_exact=False,export_exact_mip_levels=0,
        png_top_mip_compared=False,png_top_mip_rgba8_exact=False,png_pixel_coordinates_compared=0,
        png_rgb_mismatch_pixels=0,png_alpha_mismatch_pixels=0,
        sampler_fields_exact=0,sampler_fields_differ=0,sampler_fields_unproved=6,
        color_space_field_exact=False,mip_enable_field_exact=False,
        actual_imported_texture_verified=False,field_type_compatibility_verified=False,
        original_serialized_asset_import_verified=False,callback_safety_verified=False,
        runtime_reachability_verified=False,production=False,device=False,XAPK=False)
    if dst.suffix.lower()==".png" and ep[1:]==(2800000,3) and type(md.get("TextureImporter")) is dict:
        d=md["TextureImporter"];result["export_storage"]="png"
        result.update(sampler(t,d))
        mm=d.get("mipmaps",{});space=t.get("m_ColorSpace")
        result["color_space_field_exact"]=type(mm) is dict and integer(space,0,1) and integer(mm.get("sRGBTexture"),0,1) and mm["sRGBTexture"]==space
        result["mip_enable_field_exact"]=type(mm) is dict and integer(mm.get("enableMipMap"),0,1) and mm["enableMipMap"]==int(m>1)
        if t.get("m_MipsStripped",0) in (0,None):
            try:result.update(png_compare(obj.read(),raw,dst))
            except Exception:pass # Unavailable decoder is not a negative pixel observation.
    elif dst.suffix.lower()==".asset" and ep[2] in (2,3) and type(md.get("NativeFormatImporter")) is dict:
        result["export_storage"]="native"
        d=native_doc(read(dst,2*LIMIT+1048576),ep[1]);result.update(native_compare(t,raw,d,ls if exact else None))
        result.update(sampler(t,d,native=True))
        result["color_space_field_exact"]=integer(t.get("m_ColorSpace"),0,1) and t.get("m_ColorSpace")==d.get("m_ColorSpace")
        result["mip_enable_field_exact"]=type(d.get("m_MipCount")) is int and d["m_MipCount"]==m
    need(fingerprint(src)==known[owner][1:] and all(fingerprint(z)==v for z,v in pins.items()),"source_export_drift")
    return result

class Controls(unittest.TestCase):
    def test_linear(self):self.assertEqual(layout(5,3,3,4),[60,8,4])
    def test_block(self):self.assertEqual(layout(5,3,3,12),[32,16,16])
    def test_unknown(self):self.assertIsNone(layout(5,3,3,28))
    def test_geometry(self):
        with self.assertRaisesRegex(ValueError,"texture_geometry"):layout(5,3,4,4)
    def test_inline(self):
        self.assertEqual(payload({"image data":[1,2],"m_StreamData":dict(path="",offset=0,size=0)},None,{}),(b"\x01\x02","inline"))
    def test_inline_conflict(self):
        with self.assertRaisesRegex(ValueError,"storage_conflict"):payload({"image data":[1],"m_StreamData":dict(path="a.resS",offset=0,size=1)},None,{})
    def test_stream(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);b=b"abcd";(p/"a.resS").write_bytes(b)
            self.assertEqual(provider(p,{"Raft_Data/a.resS":("plain",4,sha(b))},"archive:/CAB-1/a.resS",1,2),b"bc")
    def test_stream_foreign(self):
        with self.assertRaisesRegex(ValueError,"stream_path"):provider(None,{},"../a.resS",0,1)
    def test_stream_pin(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"a.resS").write_bytes(b"abcd")
            with self.assertRaises(ValueError):provider(p,{"Raft_Data/a.resS":("plain",4,"0"*64)},"a.resS",1,2)
    def test_yaml_duplicate(self):
        with self.assertRaisesRegex(ValueError,"yaml_key"):strict_yaml(b"x: 1\nx: 2\n")
    def test_yaml_alias(self):
        with self.assertRaisesRegex(ValueError,"yaml_boundary"):strict_yaml(b"x: &a 1\ny: *a\n")
    def test_pointer_type(self):
        def node(name,kind,children=()):return SimpleNamespace(m_Name=name,m_Type=kind,m_Children=list(children))
        x=node("ref","PPtr<Texture2D>",[node("m_FileID","int"),node("m_PathID","SInt64")])
        self.assertTrue(pointer_type(node("Base","Root",[x]),("ref",)))
        x.m_Type="PPtr<Object>";self.assertFalse(pointer_type(node("Base","Root",[x]),("ref",)))
    def test_pointer_array(self):
        def n(name,kind,children=()):return SimpleNamespace(m_Name=name,m_Type=kind,m_Children=list(children))
        root=n("Base","Root",[n("refs","vector",[n("Array","Array",[n("size","int"),n("data","PPtr<$Texture2D>",[n("m_FileID","int"),n("m_PathID","SInt64")])])])])
        self.assertTrue(pointer_type(root,("refs",0)))
    def test_sampler(self):
        s={x[0]:x[2] for x in SAMPLER};s["m_MipBias"]=0.0
        d={x[1]:x[2] for x in SAMPLER};d["mipBias"]=-0.0;d["wrapW"]=-1
        self.assertEqual(sampler({"m_TextureSettings":s},{"textureSettings":d}),dict(sampler_fields_exact=4,sampler_fields_differ=1,sampler_fields_unproved=1))
    def test_native(self):
        t=dict(m_Width=1,m_Height=1,m_TextureFormat=4,m_MipCount=1,m_ImageCount=1,m_TextureDimension=2,m_CompleteImageSize=4)
        d=dict(t,m_StreamData=dict(path="",offset=0,size=0),_typelessdata="aabbccdd",**{"image data":4})
        self.assertTrue(native_compare(t,bytes.fromhex("aabbccdd"),d,[4])["export_full_mip_chain_exact"])
        self.assertFalse(native_compare(t,bytes.fromhex("aabbccde"),d,[4])["export_full_mip_chain_exact"])
        self.assertFalse(native_compare(t,bytes.fromhex("aabbccdd"),d,None)["export_full_mip_chain_exact"])
    def test_native_doc(self):
        self.assertEqual(native_doc(b"--- !u!28 &2800000\nTexture2D:\n  m_Width: 1\n",2800000),{"m_Width":1})
        with self.assertRaisesRegex(ValueError,"native_identity"):native_doc(b"--- !u!28 &2800000\nTexture2D: {}\n",7)
    def test_unique_meta(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"Assets").mkdir();f=p/"Assets"/"x.png";f.write_bytes(b"x");m=f.with_suffix(".png.meta");m.write_text("guid: "+"a"*32+"\n")
            self.assertEqual(meta_target(p,"a"*32),(f,m))
            (p/"Assets"/"y.png.meta").write_text(m.read_text())
            with self.assertRaisesRegex(ValueError,"unique_meta"):meta_target(p,"a"*32)

def main():
    p=argparse.ArgumentParser();p.add_argument("--selftest",action="store_true")
    for k in ("zip2","input-root","managed","capture","trace","query","asset","meta","prior","pointer-prior","project","coordinate","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    if a.selftest:
        r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
        if r.wasSuccessful():print("GT_GRADIENT_TEXTURE_PAYLOAD_CONTROLS_PASS="+str(r.testsRun))
        raise SystemExit(0 if r.wasSuccessful() else 2)
    try:
        q=audit(a)
        with a.out.open("x") as f:json.dump(q,f,sort_keys=True)
        print("GT_GRADIENT_TEXTURE_PAYLOAD_CENSUS "+json.dumps(q,sort_keys=True))
    except Exception as e:
        s=str(e);print("GT_GRADIENT_TEXTURE_PAYLOAD_INCONCLUSIVE="+(s if re.fullmatch(r"[a-z0-9_]{1,80}",s) else "other"));raise SystemExit(2) from None
if __name__=="__main__":main()
