"""Independent authored Unity Cubemap serialization check.

No original data acquired. Use exact authored bytes from an independent
Python implementation to distinguish face-major vs mip-major storage and
report the actual Unity editor format mapping; not GPU sampling proof.
"""
import argparse,json,re,unittest
from pathlib import Path
ROOT=Path("wm01-cubemap-layout-private")
WIDTH=128
MIPS=8
def need(ok):
    if not ok:raise ValueError("cubemap_layout_contract")

def history():
    r=json.loads(Path("clients/WHITE_MESH/actual-47603526650.json").read_text());q=r["observation"]
    need(r["run_id"]==47603526650 and r["job_id"]==145936915701 and r["head_sha"]=="11249d687e02f4afd181cf65626d29428c931593" and r["conclusion"]=="success")
    need(q["status"]=="OBSERVED_ORIGINAL_BC6H_BLOCK_CENSUS" and q["bc6h"]["blocks"]==8202 and q["bc6h"]["reserved_mode_blocks"]==0 and q["historical_payload_contract_exact"] is True)
    need(q["source_descriptor"]["format"]==24 and q["source_descriptor"]["payload_bytes"]==131232 and q["source_descriptor"]["image_count"]==6 and q["source_descriptor"]["mips"]==8)
    return q

def pattern(f,m):
    need(type(f) is int and 0<=f<6 and type(m) is int and 0<=m<MIPS)
    w=max(1,WIDTH>>m);n=((w+3)//4)**2*16;s=1+f*MIPS+m;b=bytearray(n)
    for i in range(n):
        s=(1664525*s+1013904223)&0xffffffff
        b[i]=(s>>24)&(252 if i%16==0 else 255)
    return bytes(b)

def layouts():
    pairs={(f,m):pattern(f,m) for f in range(6) for m in range(MIPS)}
    need(len(set(pairs.values()))==48)
    return {k:b"".join(pairs[x] for x in order) for k,order in (
        ("face_major",[(f,m) for f in range(6) for m in range(MIPS)]),
        ("mip_major",[(f,m) for m in range(MIPS) for f in range(6)]))}

def classify(data):
    q=layouts();need(type(data) is bytes and len(data)==len(q["face_major"])==131232)
    hits=[k for k,v in q.items() if data==v]
    return hits[0] if len(hits)==1 else "unproved"

def payload(obj,d):
    raw=d.get("image data",d.get("m_ImageData",None));sd=d.get("m_StreamData",{})
    if isinstance(sd,dict) and type(sd.get("size")) is int and sd["size"]>0:
        need(raw is None or len(raw)==0)
        from UnityPy.helpers.ResourceReader import get_resource_data
        need(sd["size"]==131232 and type(sd["offset"]) is int and sd["offset"]>=0 and type(sd["path"]) is str and 0<len(sd["path"])<=1024)
        return bytes(get_resource_data(sd["path"],obj.assets_file,sd["offset"],sd["size"]))
    need(isinstance(raw,(bytes,bytearray,list)))
    return bytes(raw)

class InspectionError(ValueError):
    def __init__(self,reason):
        super().__init__(reason);self.reason=reason

def check(ok,reason):
    if not ok:raise InspectionError(reason)

def inspect(path,out):
    import UnityPy
    check(path.is_file() and 0<path.stat().st_size<=8*1024**2,"file_extent")
    with path.open("rb") as f:prefix=f.read(16)
    out["container_type"]="unityfs" if prefix.startswith(b"UnityFS") else "text_yaml" if prefix.startswith(b"%YAML") else "binary_or_unknown"
    check(out["container_type"]!="text_yaml","text_asset_not_binary")
    env=UnityPy.load(str(path));objects=list(env.objects)
    out["object_count"]=len(objects)
    check(0<len(objects)<=64,"object_population")
    cubes=[x for x in objects if x.type.name=="Cubemap"];out["cubemap_count"]=len(cubes)
    check(len(cubes)==1,"cubemap_population")
    x=cubes[0];d=x.read_typetree(check_read=False)
    keys=("m_Width","m_Height","m_MipCount","m_ImageCount","m_TextureFormat","m_ColorSpace","m_TextureDimension","m_CompleteImageSize")
    for k in keys:
        v=d.get(k);out[k]=v if type(v) is int and -1<=v<=2**31-1 else None
    check([out[k] for k in keys[:5]]==[128,128,8,6,24],"geometry_or_format_mismatch")
    check(out["m_ColorSpace"] in (0,1),"color_space_unproved")
    try:raw=payload(x,d)
    except Exception:raise InspectionError("payload_access") from None
    out["payload_bytes"]=len(raw)
    check(len(raw)==131232,"payload_extent")
    order=classify(raw);out["serialized_order"]=order
    if order=="unproved":
        q=layouts()
        out["byte_matches_by_candidate"]={k:sum(a==b for a,b in zip(raw,v)) for k,v in q.items()}
        out["uniquely_present_authored_slices"]=sum(raw.count(pattern(f,m))==1 for f in range(6) for m in range(MIPS))
        check(False,"payload_order_or_bytes_mismatch")
    out.update(width=out["m_Width"],height=out["m_Height"],mips=out["m_MipCount"],faces=out["m_ImageCount"],raw_format=out["m_TextureFormat"],raw_color_space=out["m_ColorSpace"],
        raw_dimension=out["m_TextureDimension"],complete_image_size=out["m_CompleteImageSize"],authored_face_mip_slices_exact=48)
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--run-id",required=True);a=p.parse_args()
    o=dict(status="INCONCLUSIVE",phase="history",original_assets_acquired=False,original_face_order_verified=False,original_signedness_verified=False,game_runtime=False,physical_phone=False,white_mesh_repair_verified=False,XAPK=False)
    try:
        h=history();need(re.fullmatch(r"[0-9]+-[0-9]+",a.run_id) is not None)
        o["phase"]="editor_receipt"
        r=json.loads((ROOT/"receipt.json").read_text());need(r["run_id"]==a.run_id and r["unity_version"]=="2021.3.45f2" and r["android_target"] is True and r["private_guard"] is True)
        o.update(editor_phase=r["phase"] if r["phase"] in {"entry","format_mapping","format_support","native_creation","persist","android_bundle","cleanup","complete"} else "unknown",
            editor_format_unsigned=r["format_unsigned"] is True,editor_linear_format=r["linear_format"] is True,editor_format_supported=r["format_supported"] is True,
            editor_initial_slices=r["initial_slices"],editor_reloaded_slices=r["reloaded_slices"])
        need(r["status"]=="OBSERVED" and r["phase"]=="complete" and r["format_unsigned"] is r["linear_format"] is r["format_supported"] is r["native_asset_removed"] is r["bundle_built"] is True)
        need(r["initial_slices"]==r["reloaded_slices"]==48 and int((ROOT/"editor-exit-code").read_text().strip())==0)
        o["phase"]="serialized_asset"
        o["asset"]={};inspect(ROOT/"authored.asset",o["asset"])
        o["phase"]="android_bundle"
        b=ROOT/"bundle"/"wm01-cubemap-layout";need(b.stat().st_size==r["bundle_bytes"]);o["bundle"]={};inspect(b,o["bundle"])
        o["asset_bundle_face_mip_order_equal"]=o["asset"]["serialized_order"]==o["bundle"]["serialized_order"]
        need(o["asset_bundle_face_mip_order_equal"])
        original=h["source_descriptor"]
        o["original_metadata_compatible"]={k:o["bundle"][x]==original[y] for k,x,y in (
            ("format","raw_format","format"),("color_space","raw_color_space","raw_color_space"),("dimension","raw_dimension","texture_dimension_raw"))}
        o.update(status="OBSERVED_AUTHORED_BC6H_CUBEMAP_LAYOUT",phase="complete",actual_android_target_bundle=True,editor_texture_format_maps_unsigned=True)
    except InspectionError as e:o.update(failure_type=type(e).__name__,failure_reason=e.reason)
    except Exception as e:o.update(failure_type=type(e).__name__,failure_reason="private_failure")
    a.out.write_text(json.dumps(o,sort_keys=True)+"\n");print("WM01_CUBEMAP_LAYOUT "+json.dumps(o,sort_keys=True))
    return 0 if o["phase"]=="complete" else 2

class Controls(unittest.TestCase):
    def test_history(self):history()
    def test_orders(self):
        q=layouts();self.assertNotEqual(q["face_major"],q["mip_major"])
        for k,v in q.items():self.assertEqual(classify(v),k)
        self.assertEqual(classify(bytes(131232)),"unproved")
        with self.assertRaises(ValueError):classify(bytes(16))
    def test_inspection_gate(self):
        with self.assertRaises(InspectionError) as e:check(False,"payload_extent")
        self.assertEqual(e.exception.reason,"payload_extent")
    def test_pattern(self):
        b=pattern(0,0);self.assertEqual(len(b),16384)
        self.assertTrue(all(b[i]&3==0 for i in range(0,len(b),16)))
        self.assertEqual(len(pattern(5,7)),16)
        with self.assertRaises(ValueError):pattern(6,0)
if __name__=="__main__":raise SystemExit(main())
